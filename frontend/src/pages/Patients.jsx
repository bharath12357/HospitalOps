import { useCallback, useEffect, useState } from 'react';
import { errorMessage, patientsApi } from '../api/api.js';
import Loader from '../components/Loader.jsx';
import Message from '../components/Message.jsx';
import Modal from '../components/Modal.jsx';
import Pagination from '../components/Pagination.jsx';
import { useAuth } from '../context/AuthContext.jsx';

const BLANK = { age: '', gender: '', city: '', registration_date: '' };

function PatientForm({ initial, onSubmit, onCancel }) {
  const [form, setForm] = useState(initial);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);
  const [serverError, setServerError] = useState('');

  const submit = async (e) => {
    e.preventDefault();
    const errs = {};
    const age = Number(form.age);
    if (form.age === '' || !Number.isInteger(age) || age < 0 || age > 120) errs.age = 'Age must be a whole number 0–120.';
    if (!form.gender) errs.gender = 'Select a gender.';
    if (form.city.trim().length < 2) errs.city = 'City must be at least 2 characters.';
    if (form.registration_date && form.registration_date > new Date().toISOString().slice(0, 10)) errs.registration_date = 'Cannot be in the future.';
    setErrors(errs);
    if (Object.keys(errs).length) return;
    setSaving(true);
    try {
      await onSubmit({ ...form, age, city: form.city.trim() });
    } catch (err) {
      setServerError(errorMessage(err));
      setSaving(false);
    }
  };

  return (
    <form onSubmit={submit} noValidate className="form-grid">
      <Message>{serverError}</Message>
      <label className="field">Age
        <input type="number" min="0" max="120" value={form.age} onChange={(e) => setForm({ ...form, age: e.target.value })} />
        {errors.age && <span className="field-error">{errors.age}</span>}
      </label>
      <label className="field">Gender
        <select value={form.gender} onChange={(e) => setForm({ ...form, gender: e.target.value })}>
          <option value="">Select…</option><option>Male</option><option>Female</option><option>Other</option>
        </select>
        {errors.gender && <span className="field-error">{errors.gender}</span>}
      </label>
      <label className="field">City
        <input value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
        {errors.city && <span className="field-error">{errors.city}</span>}
      </label>
      <label className="field">Registration date
        <input type="date" value={form.registration_date || ''} onChange={(e) => setForm({ ...form, registration_date: e.target.value })} />
        {errors.registration_date && <span className="field-error">{errors.registration_date}</span>}
      </label>
      <div className="form-actions full-row">
        <button type="button" className="btn btn-outline" onClick={onCancel}>Cancel</button>
        <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Saving…' : 'Save patient'}</button>
      </div>
    </form>
  );
}

function PatientSummary({ id }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => { patientsApi.get(id).then(setData).catch((e) => setError(errorMessage(e))); }, [id]);
  if (error) return <Message>{error}</Message>;
  if (!data) return <Loader />;
  const { patient: p, summary: s } = data;
  return (
    <div>
      <div className="summary-grid">
        <div><span className="muted small">Patient ID</span><strong>PT-{String(p.patient_id).padStart(5, '0')}</strong></div>
        <div><span className="muted small">Age / Gender</span><strong>{p.age} · {p.gender}</strong></div>
        <div><span className="muted small">City</span><strong>{p.city}</strong></div>
        <div><span className="muted small">Registered</span><strong>{p.registration_date}</strong></div>
        <div><span className="muted small">Admissions</span><strong>{s.total_admissions} ({s.active_admissions} active)</strong></div>
        <div><span className="muted small">Avg length of stay</span><strong>{s.avg_length_of_stay ?? '—'} days</strong></div>
        <div><span className="muted small">Appointments</span><strong>{s.total_appointments}</strong></div>
        <div><span className="muted small">Avg satisfaction</span><strong>{s.avg_satisfaction ?? '—'}</strong></div>
      </div>
      <h4>Recent admissions</h4>
      {data.recent_admissions.length === 0 ? <p className="muted">None</p> : (
        <table className="table compact"><thead><tr><th>ID</th><th>Date</th><th>Department</th><th>Type</th><th>Status</th><th>LOS</th></tr></thead>
          <tbody>{data.recent_admissions.map((a) => (
            <tr key={a.admission_id}><td>{a.admission_id}</td><td>{a.admission_date}</td><td>{a.department_name}</td><td>{a.admission_type}</td>
              <td><span className={`badge badge-${a.admission_status.toLowerCase()}`}>{a.admission_status}</span></td><td>{a.length_of_stay ?? '—'}</td></tr>
          ))}</tbody></table>
      )}
      <h4>Recent appointments</h4>
      {data.recent_appointments.length === 0 ? <p className="muted">None</p> : (
        <table className="table compact"><thead><tr><th>ID</th><th>Date</th><th>Department</th><th>Status</th><th>Wait</th></tr></thead>
          <tbody>{data.recent_appointments.map((a) => (
            <tr key={a.appointment_id}><td>{a.appointment_id}</td><td>{a.appointment_date}</td><td>{a.department_name}</td>
              <td><span className={`badge badge-${a.appointment_status.toLowerCase()}`}>{a.appointment_status}</span></td><td>{a.waiting_time_minutes ?? '—'}</td></tr>
          ))}</tbody></table>
      )}
    </div>
  );
}

export default function Patients() {
  const { isAdmin } = useAuth();
  const [params, setParams] = useState({ page: 1, page_size: 15, search: '', gender: '', age_group: '' });
  const [search, setSearch] = useState('');
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [modal, setModal] = useState(null); // {type: 'add'|'edit'|'view', patient}

  const load = useCallback(() => {
    patientsApi.list(params).then((d) => { setData(d); setError(''); }).catch((e) => setError(errorMessage(e)));
  }, [params]);
  useEffect(() => { load(); }, [load]);

  const save = async (form) => {
    if (modal.type === 'add') {
      const res = await patientsApi.create(form);
      setNotice(`${res.message} ID: ${res.data.patient_id}`);
    } else {
      const res = await patientsApi.update(modal.patient.patient_id, form);
      setNotice(res.message);
    }
    setModal(null);
    load();
  };

  const remove = async (p) => {
    if (!window.confirm(`Delete patient ${p.patient_id}? Only patients without linked records can be deleted.`)) return;
    try {
      const res = await patientsApi.remove(p.patient_id);
      setNotice(res.message);
      load();
    } catch (e) {
      setError(errorMessage(e));
    }
  };

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Patients</h1><p className="muted">Synthetic patient register — no names or personal identifiers are stored.</p></div>
        <button className="btn btn-primary" onClick={() => setModal({ type: 'add' })}>+ Add patient</button>
      </div>
      <form className="filter-bar card" onSubmit={(e) => { e.preventDefault(); setParams({ ...params, page: 1, search: search.trim() }); }}>
        <label>Search<input placeholder="Patient ID or city" value={search} onChange={(e) => setSearch(e.target.value)} /></label>
        <label>Gender
          <select value={params.gender} onChange={(e) => setParams({ ...params, page: 1, gender: e.target.value })}>
            <option value="">All</option><option>Male</option><option>Female</option><option>Other</option>
          </select>
        </label>
        <label>Age group
          <select value={params.age_group} onChange={(e) => setParams({ ...params, page: 1, age_group: e.target.value })}>
            <option value="">All</option>{['0-17', '18-34', '35-49', '50-64', '65+'].map((g) => <option key={g}>{g}</option>)}
          </select>
        </label>
        <div className="filter-actions">
          <button className="btn btn-primary" type="submit">Search</button>
          <button className="btn btn-outline" type="button" onClick={() => { setSearch(''); setParams({ page: 1, page_size: 15, search: '', gender: '', age_group: '' }); }}>Reset</button>
        </div>
      </form>
      <Message onClose={() => setError('')}>{error}</Message>
      <Message type="success" onClose={() => setNotice('')}>{notice}</Message>
      {!data ? <Loader /> : (
        <div className="card table-card">
          <div className="table-scroll">
            <table className="table">
              <thead><tr><th>Patient ID</th><th>Age</th><th>Age group</th><th>Gender</th><th>City</th><th>Registered</th><th>Admissions</th><th>Actions</th></tr></thead>
              <tbody>
                {data.items.length === 0 && <tr><td colSpan="8" className="empty-cell">No patients match your filters.</td></tr>}
                {data.items.map((p) => (
                  <tr key={p.patient_id}>
                    <td>PT-{String(p.patient_id).padStart(5, '0')}</td><td>{p.age}</td><td>{p.age_group}</td><td>{p.gender}</td>
                    <td>{p.city}</td><td>{p.registration_date}</td><td>{p.admissions}</td>
                    <td className="actions">
                      <button className="btn btn-link" onClick={() => setModal({ type: 'view', patient: p })}>View</button>
                      <button className="btn btn-link" onClick={() => setModal({ type: 'edit', patient: p })}>Edit</button>
                      {isAdmin && <button className="btn btn-link danger" onClick={() => remove(p)}>Delete</button>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pagination page={data.page} totalPages={data.total_pages} total={data.total} onPage={(page) => setParams({ ...params, page })} />
        </div>
      )}
      {modal?.type === 'add' && (
        <Modal title="Add patient" onClose={() => setModal(null)}>
          <PatientForm initial={BLANK} onSubmit={save} onCancel={() => setModal(null)} />
        </Modal>
      )}
      {modal?.type === 'edit' && (
        <Modal title={`Edit patient ${modal.patient.patient_id}`} onClose={() => setModal(null)}>
          <PatientForm initial={{ age: modal.patient.age, gender: modal.patient.gender, city: modal.patient.city, registration_date: modal.patient.registration_date }}
            onSubmit={save} onCancel={() => setModal(null)} />
        </Modal>
      )}
      {modal?.type === 'view' && (
        <Modal title="Patient summary" wide onClose={() => setModal(null)}>
          <PatientSummary id={modal.patient.patient_id} />
        </Modal>
      )}
    </div>
  );
}
