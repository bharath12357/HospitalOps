import { useCallback, useEffect, useState } from 'react';
import { appointmentsApi, departmentsApi, errorMessage } from '../api/api.js';
import Loader from '../components/Loader.jsx';
import Message from '../components/Message.jsx';
import Modal from '../components/Modal.jsx';
import Pagination from '../components/Pagination.jsx';

const INITIAL = { page: 1, page_size: 15, search: '', department_id: '', status: '', start_date: '', end_date: '' };
const STATUSES = ['Scheduled', 'Completed', 'Cancelled', 'No-Show'];
const today = () => new Date().toISOString().slice(0, 10);

function AppointmentForm({ departments, initial, isEdit, onSubmit, onCancel }) {
  const [form, setForm] = useState(initial);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (!isEdit && (!form.patient_id || Number(form.patient_id) < 1)) { setError('A valid patient ID is required.'); return; }
    if (!form.department_id || !form.appointment_date) { setError('Department and date are required.'); return; }
    if (form.appointment_status === 'Completed' && (form.waiting_time_minutes === '' || Number(form.waiting_time_minutes) < 0)) {
      setError('Enter a non-negative waiting time for completed appointments.'); return;
    }
    if (['Completed', 'No-Show'].includes(form.appointment_status) && form.appointment_date > today()) {
      setError(`A future appointment cannot be marked ${form.appointment_status}.`); return;
    }
    const body = {
      department_id: Number(form.department_id), appointment_date: form.appointment_date, appointment_status: form.appointment_status,
      waiting_time_minutes: form.appointment_status === 'Completed' ? Number(form.waiting_time_minutes) : null,
    };
    if (!isEdit) body.patient_id = Number(form.patient_id);
    setSaving(true);
    try { await onSubmit(body); } catch (err) { setError(errorMessage(err)); setSaving(false); }
  };

  return (
    <form onSubmit={submit} className="form-grid" noValidate>
      <Message>{error}</Message>
      {!isEdit && <label className="field">Patient ID<input type="number" min="1" value={form.patient_id} onChange={(e) => setForm({ ...form, patient_id: e.target.value })} /></label>}
      <label className="field">Department
        <select value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })}>
          <option value="">Select…</option>{departments.map((d) => <option key={d.department_id} value={d.department_id}>{d.department_name}</option>)}
        </select>
      </label>
      <label className="field">Date<input type="date" value={form.appointment_date} onChange={(e) => setForm({ ...form, appointment_date: e.target.value })} /></label>
      <label className="field">Status
        <select value={form.appointment_status} onChange={(e) => setForm({ ...form, appointment_status: e.target.value })}>
          {STATUSES.map((s) => <option key={s}>{s}</option>)}
        </select>
      </label>
      {form.appointment_status === 'Completed' && (
        <label className="field">Waiting time (min)<input type="number" min="0" value={form.waiting_time_minutes} onChange={(e) => setForm({ ...form, waiting_time_minutes: e.target.value })} /></label>
      )}
      <div className="form-actions full-row">
        <button type="button" className="btn btn-outline" onClick={onCancel}>Cancel</button>
        <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Saving…' : 'Save'}</button>
      </div>
    </form>
  );
}

export default function Appointments() {
  const [params, setParams] = useState(INITIAL);
  const [draft, setDraft] = useState(INITIAL);
  const [data, setData] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [modal, setModal] = useState(null);

  useEffect(() => { departmentsApi.list().then(setDepartments).catch(() => {}); }, []);
  const load = useCallback(() => {
    appointmentsApi.list(params).then((d) => { setData(d); setError(''); }).catch((e) => setError(errorMessage(e)));
  }, [params]);
  useEffect(() => { load(); }, [load]);

  const save = async (body) => {
    const res = modal.type === 'new' ? await appointmentsApi.create(body) : await appointmentsApi.update(modal.appt.appointment_id, body);
    setNotice(res.message);
    setModal(null);
    load();
  };

  const apply = (e) => {
    e.preventDefault();
    if (draft.search && !/^\d+$/.test(draft.search.trim())) { setError('Search accepts an appointment ID or patient ID (numbers only).'); return; }
    if (draft.start_date && draft.end_date && draft.start_date > draft.end_date) { setError('Start date cannot be after end date.'); return; }
    setParams({ ...draft, search: draft.search.trim(), page: 1 });
  };

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Appointments</h1><p className="muted">Outpatient appointments. Waiting time is recorded for completed visits only.</p></div>
        <button className="btn btn-primary" onClick={() => setModal({ type: 'new' })}>+ New appointment</button>
      </div>
      <form className="filter-bar card" onSubmit={apply}>
        <label>Search<input placeholder="Appointment or patient ID" value={draft.search} onChange={(e) => setDraft({ ...draft, search: e.target.value })} /></label>
        <label>Department
          <select value={draft.department_id} onChange={(e) => setDraft({ ...draft, department_id: e.target.value })}>
            <option value="">All</option>{departments.map((d) => <option key={d.department_id} value={d.department_id}>{d.department_name}</option>)}
          </select>
        </label>
        <label>Status
          <select value={draft.status} onChange={(e) => setDraft({ ...draft, status: e.target.value })}>
            <option value="">All</option>{STATUSES.map((s) => <option key={s}>{s}</option>)}
          </select>
        </label>
        <label>From<input type="date" value={draft.start_date} onChange={(e) => setDraft({ ...draft, start_date: e.target.value })} /></label>
        <label>To<input type="date" value={draft.end_date} onChange={(e) => setDraft({ ...draft, end_date: e.target.value })} /></label>
        <div className="filter-actions">
          <button className="btn btn-primary" type="submit">Apply</button>
          <button className="btn btn-outline" type="button" onClick={() => { setDraft(INITIAL); setParams(INITIAL); }}>Reset</button>
        </div>
      </form>
      <Message onClose={() => setError('')}>{error}</Message>
      <Message type="success" onClose={() => setNotice('')}>{notice}</Message>
      {!data ? <Loader /> : (
        <div className="card table-card">
          <div className="table-scroll">
            <table className="table">
              <thead><tr><th>ID</th><th>Patient</th><th>Department</th><th>Date</th><th>Status</th><th>Wait (min)</th><th>Action</th></tr></thead>
              <tbody>
                {data.items.length === 0 && <tr><td colSpan="7" className="empty-cell">No appointments match your filters.</td></tr>}
                {data.items.map((a) => (
                  <tr key={a.appointment_id}>
                    <td>{a.appointment_id}</td><td>PT-{String(a.patient_id).padStart(5, '0')}</td><td>{a.department_name}</td><td>{a.appointment_date}</td>
                    <td><span className={`badge badge-${a.appointment_status.toLowerCase()}`}>{a.appointment_status}</span></td>
                    <td>{a.waiting_time_minutes ?? '—'}</td>
                    <td><button className="btn btn-link" onClick={() => setModal({ type: 'edit', appt: a })}>Update</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} totalPages={data.total_pages} total={data.total} onPage={(page) => setParams({ ...params, page })} />
        </div>
      )}
      {modal?.type === 'new' && (
        <Modal title="New appointment" onClose={() => setModal(null)}>
          <AppointmentForm departments={departments} onSubmit={save} onCancel={() => setModal(null)}
            initial={{ patient_id: '', department_id: '', appointment_date: today(), appointment_status: 'Scheduled', waiting_time_minutes: '' }} />
        </Modal>
      )}
      {modal?.type === 'edit' && (
        <Modal title={`Update appointment ${modal.appt.appointment_id}`} onClose={() => setModal(null)}>
          <AppointmentForm departments={departments} isEdit onSubmit={save} onCancel={() => setModal(null)}
            initial={{ department_id: modal.appt.department_id, appointment_date: modal.appt.appointment_date,
              appointment_status: modal.appt.appointment_status, waiting_time_minutes: modal.appt.waiting_time_minutes ?? '' }} />
        </Modal>
      )}
    </div>
  );
}
