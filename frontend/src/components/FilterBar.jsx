import { useEffect, useState } from 'react';
import { departmentsApi } from '../api/api.js';

// Shared date-range + department filter used by Dashboard, Analytics and Reports.
export default function FilterBar({ value, onChange, children }) {
  const [departments, setDepartments] = useState([]);
  const [draft, setDraft] = useState(value);
  const [error, setError] = useState('');

  useEffect(() => {
    departmentsApi.list().then(setDepartments).catch(() => setDepartments([]));
  }, []);

  useEffect(() => setDraft(value), [value]);

  const apply = (e) => {
    e.preventDefault();
    if (draft.start_date && draft.end_date && draft.start_date > draft.end_date) {
      setError('Start date cannot be after end date.');
      return;
    }
    setError('');
    onChange(draft);
  };

  const reset = () => {
    const empty = { start_date: '', end_date: '', department_id: '' };
    setDraft(empty);
    setError('');
    onChange(empty);
  };

  return (
    <form className="filter-bar card" onSubmit={apply}>
      <label>
        From
        <input type="date" value={draft.start_date} onChange={(e) => setDraft({ ...draft, start_date: e.target.value })} />
      </label>
      <label>
        To
        <input type="date" value={draft.end_date} onChange={(e) => setDraft({ ...draft, end_date: e.target.value })} />
      </label>
      <label>
        Department
        <select value={draft.department_id} onChange={(e) => setDraft({ ...draft, department_id: e.target.value })}>
          <option value="">All departments</option>
          {departments.map((d) => (
            <option key={d.department_id} value={d.department_id}>{d.department_name}</option>
          ))}
        </select>
      </label>
      <div className="filter-actions">
        <button type="submit" className="btn btn-primary">Apply</button>
        <button type="button" className="btn btn-outline" onClick={reset}>Reset</button>
        {children}
      </div>
      {error && <div className="field-error full-row">{error}</div>}
    </form>
  );
}
