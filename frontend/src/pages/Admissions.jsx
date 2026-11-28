import { useCallback, useEffect, useState } from 'react';
import { admissionsApi, departmentsApi, errorMessage } from '../api/api.js';
import Loader from '../components/Loader.jsx';
import Message from '../components/Message.jsx';
import Modal from '../components/Modal.jsx';
import Pagination from '../components/Pagination.jsx';
import { useAuth } from '../context/AuthContext.jsx';

const INITIAL = { page: 1, page_size: 15, search: '', department_id: '', admission_type: '', status: '', start_date: '', end_date: '' };
const today = () => new Date().toISOString().slice(0, 10);

function NewAdmissionForm({ departments, onDone, onCancel }) {
  const [form, setForm] = useState({ patient_id: '', department_id: '', admission_type: 'Emergency', admission_date: today(), waiting_time_minutes: '' });
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const submit = async (e) => {
    e.preventDefault();
    if (!form.patient_id || !form.department_id) { setError('Patient ID and department are required.'); return; }
    if (form.waiting_time_minutes !== '' && Number(form.waiting_time_minutes) < 0) { setError('Waiting time cannot be negative.'); return; }
    setSaving(true);
    try {
      const res = await admissionsApi.create({ ...form, patient_id: Number(form.patient_id), department_id: Number(form.department_id),
        waiting_time_minutes: form.waiting_time_minutes === '' ? 0 : Number(form.waiting_time_minutes) });
      onDone(res.message);
    } catch (err) { setError(errorMessage(err)); setSaving(false); }
  };
  return (
    <form onSubmit={submit} className="form-grid" noValidate>
      <Message>{error}</Message>
      <label className="field">Patient ID<input type="number" min="1" value={form.patient_id} onChange={(e) => setForm({ ...form, patient_id: e.target.value })} /></label>
      <label className="field">Department
        <select value={form.department_id} onChange={(e) => setForm({ ...form, department_id: e.target.value })}>
          <option value="">Select…</option>
          {departments.map((d) => <option key={d.department_id} value={d.department_id}>{d.department_name} ({d.available_beds} beds free)</option>)}
        </select>
      </label>
      <label className="field">Admission type
        <select value={form.admission_type} onChange={(e) => setForm({ ...form, admission_type: e.target.value })}>
          <option>Emergency</option><option>Urgent</option><option>Scheduled</option>
        </select>
      </label>
      <label className="field">Admission date<input type="date" max={today()} value={form.admission_date} onChange={(e) => setForm({ ...form, admission_date: e.target.value })} /></label>
      <label className="field">Waiting time (min)<input type="number" min="0" value={form.waiting_time_minutes} onChange={(e) => setForm({ ...form, waiting_time_minutes: e.target.value })} /></label>
      <div className="form-actions full-row">
        <button type="button" className="btn btn-outline" onClick={onCancel}>Cancel</button>
        <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Saving…' : 'Admit patient'}</button>
      </div>
    </form>
  );
}

function DischargeForm({ admission, onDone, onCancel }) {
  const [form, setForm] = useState({ discharge_date: today(), discharge_type: 'Routine Home' });
  const [error, setError] = useState('');
  const submit = async (e) => {
    e.preventDefault();
    if (form.discharge_date < admission.admission_date) { setError('Discharge date cannot be before admission date.'); return; }
    try { const res = await admissionsApi.discharge(admission.admission_id, form); onDone(res.message); }
    catch (err) { setError(errorMessage(err)); }
  };
  return (
    <form onSubmit={submit} className="form-grid">
      <Message>{error}</Message>
      <p className="full-row muted">Admission {admission.admission_id} · Patient {admission.patient_id} · admitted {admission.admission_date}</p>
      <label className="field">Discharge date<input type="date" min={admission.admission_date} max={today()} value={form.discharge_date} onChange={(e) => setForm({ ...form, discharge_date: e.target.value })} /></label>
      <label className="field">Discharge type
        <select value={form.discharge_type} onChange={(e) => setForm({ ...form, discharge_type: e.target.value })}>
          {['Routine Home', 'Home Health Care', 'Transferred', 'Left Against Medical Advice'].map((t) => <option key={t}>{t}</option>)}
        </select>
      </label>
      <div className="form-actions full-row">
        <button type="button" className="btn btn-outline" onClick={onCancel}>Cancel</button>
        <button type="submit" className="btn btn-primary">Discharge</button>
      </div>
    </form>
  );
}

export default function Admissions() {
  const { isAdmin } = useAuth();
  const [params, setParams] = useState(INITIAL);
  const [draft, setDraft] = useState(INITIAL);
  const [data, setData] = useState(null);
  const [departments, setDepartments] = useState([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [modal, setModal] = useState(null);

  const loadDepts = () => departmentsApi.list().then(setDepartments).catch(() => {});
  useEffect(() => { loadDepts(); }, []);
  const load = useCallback(() => {
    admissionsApi.list(params).then((d) => { setData(d); setError(''); }).catch((e) => setError(errorMessage(e)));
  }, [params]);
  useEffect(() => { load(); }, [load]);

  const done = (msg) => { setNotice(msg); setModal(null); load(); loadDepts(); };
  const apply = (e) => {
    e.preventDefault();
    if (draft.search && !/^\d+$/.test(draft.search.trim())) { setError('Search accepts an admission ID or patient ID (numbers only).'); return; }
    if (draft.start_date && draft.end_date && draft.start_date > draft.end_date) { setError('Start date cannot be after end date.'); return; }
    setParams({ ...draft, search: draft.search.trim(), page: 1 });
  };

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Admissions</h1><p className="muted">Inpatient admissions with department, type, status and discharge details.</p></div>
        {isAdmin && <button className="btn btn-primary" onClick={() => setModal({ type: 'new' })}>+ New admission</button>}
      </div>
      <form className="filter-bar card" onSubmit={apply}>
        <label>Search<input placeholder="Admission or patient ID" value={draft.search} onChange={(e) => setDraft({ ...draft, search: e.target.value })} /></label>
        <label>Department
          <select value={draft.department_id} onChange={(e) => setDraft({ ...draft, department_id: e.target.value })}>
            <option value="">All</option>{departments.map((d) => <option key={d.department_id} value={d.department_id}>{d.department_name}</option>)}
          </select>
        </label>
        <label>Type
          <select value={draft.admission_type} onChange={(e) => setDraft({ ...draft, admission_type: e.target.value })}>
            <option value="">All</option><option>Emergency</option><option>Urgent</option><option>Scheduled</option>
          </select>
        </label>
        <label>Status
          <select value={draft.status} onChange={(e) => setDraft({ ...draft, status: e.target.value })}>
            <option value="">All</option><option>Admitted</option><option>Discharged</option>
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
              <thead><tr><th>ID</th><th>Patient</th><th>Department</th><th>Admission date</th><th>Type</th><th>Status</th><th>Discharge date</th><th>LOS (days)</th><th>Wait (min)</th>{isAdmin && <th>Action</th>}</tr></thead>
              <tbody>
                {data.items.length === 0 && <tr><td colSpan="10" className="empty-cell">No admissions match your filters.</td></tr>}
                {data.items.map((a) => (
                  <tr key={a.admission_id}>
                    <td>{a.admission_id}</td><td>PT-{String(a.patient_id).padStart(5, '0')}</td><td>{a.department_name}</td><td>{a.admission_date}</td>
                    <td><span className={`badge badge-type-${a.admission_type.toLowerCase()}`}>{a.admission_type}</span></td>
                    <td><span className={`badge badge-${a.admission_status.toLowerCase()}`}>{a.admission_status}</span></td>
                    <td>{a.discharge_date || '—'}</td><td>{a.length_of_stay ?? '—'}</td><td>{a.waiting_time_minutes}</td>
                    {isAdmin && <td>{a.admission_status === 'Admitted' && <button className="btn btn-link" onClick={() => setModal({ type: 'discharge', admission: a })}>Discharge</button>}</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} totalPages={data.total_pages} total={data.total} onPage={(page) => setParams({ ...params, page })} />
        </div>
      )}
      {modal?.type === 'new' && <Modal title="New admission" onClose={() => setModal(null)}><NewAdmissionForm departments={departments} onDone={done} onCancel={() => setModal(null)} /></Modal>}
      {modal?.type === 'discharge' && <Modal title="Discharge patient" onClose={() => setModal(null)}><DischargeForm admission={modal.admission} onDone={done} onCancel={() => setModal(null)} /></Modal>}
    </div>
  );
}
