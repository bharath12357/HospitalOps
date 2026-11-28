import { useEffect, useState } from 'react';
import { departmentsApi, errorMessage } from '../api/api.js';
import Loader from '../components/Loader.jsx';
import Message from '../components/Message.jsx';

export default function Departments() {
  const [rows, setRows] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => { departmentsApi.list().then(setRows).catch((e) => setError(errorMessage(e))); }, []);

  if (error) return <Message>{error}</Message>;
  if (!rows) return <Loader />;
  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Departments</h1><p className="muted">Capacity, staffing and performance per department (calculated live from the database).</p></div>
      </div>
      <div className="dept-grid">
        {rows.map((d) => (
          <div key={d.department_id} className="card dept-card">
            <div className="dept-head">
              <h3>{d.department_name}</h3>
              <span className="badge">{d.department_type}</span>
            </div>
            <div className="occ-bar" title={`${d.occupancy_pct}% occupied`}>
              <div className={`occ-fill ${d.occupancy_pct > 85 ? 'high' : ''}`} style={{ width: `${Math.min(100, d.occupancy_pct)}%` }} />
            </div>
            <p className="small muted">{d.occupied_beds} of {d.total_beds} beds occupied · {d.available_beds} available ({d.occupancy_pct}%)</p>
            <dl className="dept-stats">
              <div><dt>Admissions</dt><dd>{d.admissions.toLocaleString()}</dd></div>
              <div><dt>Avg LOS</dt><dd>{d.avg_los ?? '—'} d</dd></div>
              <div><dt>Avg wait</dt><dd>{d.avg_wait_min ?? '—'} min</dd></div>
              <div><dt>Satisfaction</dt><dd>{d.avg_satisfaction ?? '—'}</dd></div>
              <div><dt>Staff</dt><dd>{d.staff_count}</dd></div>
              <div><dt>Readmission</dt><dd>{d.readmission_pct}%</dd></div>
              <div><dt>Completion</dt><dd>{d.past_appointments ? `${d.completion_pct}%` : 'n/a'}</dd></div>
              <div><dt>Efficiency rank</dt><dd>#{d.efficiency_rank}</dd></div>
            </dl>
          </div>
        ))}
      </div>
    </div>
  );
}
