import { useEffect, useState } from 'react';
import { errorMessage, reportsApi } from '../api/api.js';
import FilterBar from '../components/FilterBar.jsx';
import KpiCard from '../components/KpiCard.jsx';
import Loader from '../components/Loader.jsx';
import Message from '../components/Message.jsx';

const EMPTY = { start_date: '', end_date: '', department_id: '' };

export default function Reports() {
  const [filters, setFilters] = useState(EMPTY);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [busy, setBusy] = useState('');

  useEffect(() => { reportsApi.list(filters).then(setData).catch((e) => setError(errorMessage(e))); }, [filters]);

  const download = async (key, format) => {
    setBusy(`${key}-${format}`);
    try {
      const name = await reportsApi.download(key, format, filters);
      setNotice(`Downloaded ${name}`);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy('');
    }
  };

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Reports</h1><p className="muted">Download CSV or Excel (.xlsx) reports generated from the database. Filters apply to every report except the patient list.</p></div>
      </div>
      <FilterBar value={filters} onChange={setFilters} />
      <Message onClose={() => setError('')}>{error}</Message>
      <Message type="success" onClose={() => setNotice('')}>{notice}</Message>
      {!data ? <Loader /> : (
        <>
          <div className="kpi-grid">
            <KpiCard label="Admissions" value={data.summary.total_admissions} />
            <KpiCard label="Discharges" value={data.summary.total_discharges} />
            <KpiCard label="Bed Occupancy" value={data.summary.bed_occupancy_pct} unit="%" />
            <KpiCard label="Avg Length of Stay" value={data.summary.avg_length_of_stay} unit="days" />
            <KpiCard label="Appointment Completion" value={data.summary.appointment_completion_pct} unit="%" />
            <KpiCard label="Satisfaction" value={data.summary.patient_satisfaction} unit="/ 5" />
            <KpiCard label="30-Day Readmission" value={data.summary.readmission_rate_30d} unit="%" />
          </div>
          <div className="card table-card">
            <table className="table">
              <thead><tr><th>Report</th><th>Description</th><th>Download</th></tr></thead>
              <tbody>
                {data.reports.map((r) => (
                  <tr key={r.key}>
                    <td><code>{r.key}</code></td><td>{r.description}</td>
                    <td className="actions">
                      <button className="btn btn-outline btn-sm" disabled={!!busy} onClick={() => download(r.key, 'csv')}>{busy === `${r.key}-csv` ? '…' : 'CSV'}</button>
                      <button className="btn btn-primary btn-sm" disabled={!!busy} onClick={() => download(r.key, 'xlsx')}>{busy === `${r.key}-xlsx` ? '…' : 'Excel'}</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="muted small">The full multi-sheet workbook with formulas, charts and conditional formatting is created by <code>python scripts\export_excel.py</code> into <code>data\exports\HospitalOps_Analytics_Report.xlsx</code>.</p>
        </>
      )}
    </div>
  );
}
