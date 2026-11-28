import { useCallback, useEffect, useRef, useState } from 'react';
import {
  Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ReferenceLine, Tooltip, XAxis, YAxis,
} from 'recharts';
import { dashboardApi, errorMessage } from '../api/api.js';
import ChartCard, { COLORS, STATUS_COLORS } from '../components/ChartCard.jsx';
import FilterBar from '../components/FilterBar.jsx';
import KpiCard from '../components/KpiCard.jsx';
import Loader from '../components/Loader.jsx';
import Message from '../components/Message.jsx';
import { useAuth } from '../context/AuthContext.jsx';

const REFRESH_MS = 60000;
const EMPTY = { start_date: '', end_date: '', department_id: '' };
const CODES = {
  Emergency: 'ED', Cardiology: 'CARD', Orthopedics: 'ORTH', Pediatrics: 'PED', 'General Medicine': 'GM', Neurology: 'NEURO',
  Oncology: 'ONC', 'General Surgery': 'SURG', 'Obstetrics & Gynecology': 'OBG', 'Intensive Care Unit': 'ICU',
};
const short = (name) => CODES[name] || name.split(' ').map((w) => w[0]).join('').toUpperCase();

export default function Dashboard() {
  const { isAdmin } = useAuth();
  const [filters, setFilters] = useState(EMPTY);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [autoRefresh, setAutoRefresh] = useState(true);
  const filtersRef = useRef(filters);
  filtersRef.current = filters;

  const load = useCallback(async (f = filtersRef.current, quiet = false) => {
    if (!quiet) setRefreshing(true);
    try {
      const [summary, admissions, beds, appointments, departments] = await Promise.all([
        dashboardApi.summary(f), dashboardApi.admissions(f), dashboardApi.bedOccupancy(f),
        dashboardApi.appointments(f), dashboardApi.departments(f),
      ]);
      setData({ summary, admissions, beds, appointments, departments });
      setError('');
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => { load(filters); }, [filters, load]);

  useEffect(() => {
    if (!autoRefresh) return undefined;
    const id = setInterval(() => load(filtersRef.current, true), REFRESH_MS);
    return () => clearInterval(id);
  }, [autoRefresh, load]);

  const simulate = async () => {
    try {
      const res = await dashboardApi.simulate();
      setNotice(res.message);
      load();
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  if (loading) return <Loader text="Loading dashboard…" />;
  if (!data) return <Message>{error}</Message>;

  const k = data.summary.kpis;
  const alerts = data.summary.alerts;
  const depts = data.departments.map((d) => ({ ...d, short: short(d.department_name) }));
  const updated = new Date(data.summary.updated_at).toLocaleString();

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>{isAdmin ? 'Admin Dashboard' : 'Analyst Dashboard'}</h1>
          <p className="muted">Near-real-time operational view · <span className="sim-badge">Simulated synthetic data</span></p>
        </div>
        <div className="head-actions">
          <span className="muted small">Updated: {updated}</span>
          <label className="toggle small">
            <input type="checkbox" checked={autoRefresh} onChange={(e) => setAutoRefresh(e.target.checked)} /> Auto-refresh 60s
          </label>
          <button className="btn btn-primary" onClick={() => load()} disabled={refreshing}>
            {refreshing ? 'Refreshing…' : '⟳ Refresh'}
          </button>
          {isAdmin && <button className="btn btn-accent" onClick={simulate}>Simulate new activity</button>}
        </div>
      </div>

      <FilterBar value={filters} onChange={setFilters} />
      <Message type="error" onClose={() => setError('')}>{error}</Message>
      <Message type="success" onClose={() => setNotice('')}>{notice}</Message>

      <div className="card alerts-card">
        <h3>Operational alerts <span className="count-pill">{alerts.items.length}</span></h3>
        <p className="muted small">
          Thresholds (configurable in .env): occupancy &gt; {alerts.thresholds.occupancy_pct}% · cancellations &gt; {alerts.thresholds.cancellation_pct}% ·
          wait &gt; {alerts.thresholds.wait_minutes} min · satisfaction &lt; {alerts.thresholds.satisfaction_min}
        </p>
        {alerts.items.length === 0 ? (
          <p className="ok-text">All departments are within thresholds.</p>
        ) : (
          <ul className="alert-list">
            {alerts.items.map((a, i) => (
              <li key={i} className={`alert-item ${a.severity}`}><span className="alert-dot" />{a.message}</li>
            ))}
          </ul>
        )}
      </div>

      <div className="kpi-grid">
        <KpiCard label="Total Patients" value={k.total_patients} hint={filters.department_id || filters.start_date ? 'Patients admitted in filter' : 'Registered'} />
        <KpiCard label="Total Admissions" value={k.total_admissions} />
        <KpiCard label="Today's Admissions" value={k.todays_admissions} hint={k.reference_date ? `As of ${k.reference_date}` : ''} tone="accent" />
        <KpiCard label="Total Discharges" value={k.total_discharges} />
        <KpiCard label="Available Beds" value={k.available_beds} hint={`of ${k.total_beds} beds`} tone="good" />
        <KpiCard label="Occupied Beds" value={k.occupied_beds} />
        <KpiCard label="Bed Occupancy" value={k.bed_occupancy_pct} unit="%" tone={k.bed_occupancy_pct > alerts.thresholds.occupancy_pct ? 'bad' : 'default'} />
        <KpiCard label="Avg Waiting Time" value={k.avg_waiting_time_min} unit="min" tone={k.avg_waiting_time_min > alerts.thresholds.wait_minutes ? 'bad' : 'default'} />
        <KpiCard label="Avg Length of Stay" value={k.avg_length_of_stay} unit="days" />
        <KpiCard label="Appointment Completion" value={k.appointment_completion_pct} unit="%" />
        <KpiCard label="Patient Satisfaction" value={k.patient_satisfaction} unit="/ 5" tone={k.patient_satisfaction < alerts.thresholds.satisfaction_min ? 'bad' : 'good'} />
        <KpiCard label="30-Day Readmission" value={k.readmission_rate_30d} unit="%" hint="Re-admitted 1–30 days after discharge" />
      </div>

      <div className="chart-grid">
        <ChartCard title="Monthly admissions trend" empty={!data.admissions.monthly.length}>
          <LineChart data={data.admissions.monthly}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
            <XAxis dataKey="month" fontSize={12} />
            <YAxis fontSize={12} />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="admissions" name="All admissions" stroke={COLORS[0]} strokeWidth={2.5} />
            <Line type="monotone" dataKey="emergency" name="Emergency" stroke={COLORS[3]} strokeWidth={2} />
            <Line type="monotone" dataKey="scheduled" name="Scheduled" stroke={COLORS[2]} strokeWidth={2} />
          </LineChart>
        </ChartCard>

        <ChartCard title="Department-wise admissions" empty={!depts.length}>
          <BarChart data={depts}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
            <XAxis dataKey="short" fontSize={11} interval={0} />
            <YAxis fontSize={12} />
            <Tooltip labelFormatter={(_, p) => p?.[0]?.payload?.department_name} />
            <Bar dataKey="admissions" name="Admissions" fill={COLORS[0]} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ChartCard>

        <ChartCard title="Bed occupancy by department" subtitle="Current snapshot" empty={!data.beds.by_department.length}>
          <BarChart data={data.beds.by_department} layout="vertical" margin={{ left: 30 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
            <XAxis type="number" domain={[0, 100]} unit="%" fontSize={12} />
            <YAxis type="category" dataKey="department_name" width={130} fontSize={11} />
            <Tooltip />
            <ReferenceLine x={alerts.thresholds.occupancy_pct} stroke="#e63946" strokeDasharray="4 4" />
            <Bar dataKey="occupancy_pct" name="Occupancy %" radius={[0, 4, 4, 0]}>
              {data.beds.by_department.map((d, i) => (
                <Cell key={i} fill={d.occupancy_pct > alerts.thresholds.occupancy_pct ? '#e76f51' : COLORS[1]} />
              ))}
            </Bar>
          </BarChart>
        </ChartCard>

        <ChartCard title="Appointment status distribution" empty={!data.appointments.status.length}>
          <PieChart>
            <Pie data={data.appointments.status} dataKey="count" nameKey="status" innerRadius={60} outerRadius={100} paddingAngle={2} label>
              {data.appointments.status.map((s, i) => <Cell key={i} fill={STATUS_COLORS[s.status] || COLORS[i]} />)}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        </ChartCard>

        <ChartCard title="Waiting time analysis" subtitle="Average admission wait (minutes)" empty={!depts.length}>
          <BarChart data={depts}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
            <XAxis dataKey="short" fontSize={11} interval={0} />
            <YAxis fontSize={12} />
            <Tooltip labelFormatter={(_, p) => p?.[0]?.payload?.department_name} />
            <ReferenceLine y={alerts.thresholds.wait_minutes} stroke="#e63946" strokeDasharray="4 4" />
            <Bar dataKey="avg_wait_min" name="Avg wait (min)" fill={COLORS[2]} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ChartCard>

        <ChartCard title="Average length of stay" subtitle="Days, discharged patients" empty={!depts.length}>
          <BarChart data={depts}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
            <XAxis dataKey="short" fontSize={11} interval={0} />
            <YAxis fontSize={12} />
            <Tooltip labelFormatter={(_, p) => p?.[0]?.payload?.department_name} />
            <Bar dataKey="avg_los" name="Avg LOS (days)" fill={COLORS[7]} radius={[4, 4, 0, 0]} />
          </BarChart>
        </ChartCard>

        <ChartCard title="Patient satisfaction" subtitle="Average score (1–5) by department" empty={!depts.length}>
          <BarChart data={depts}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
            <XAxis dataKey="short" fontSize={11} interval={0} />
            <YAxis domain={[0, 5]} fontSize={12} />
            <Tooltip labelFormatter={(_, p) => p?.[0]?.payload?.department_name} />
            <ReferenceLine y={alerts.thresholds.satisfaction_min} stroke="#e63946" strokeDasharray="4 4" />
            <Bar dataKey="avg_satisfaction" name="Satisfaction" radius={[4, 4, 0, 0]}>
              {depts.map((d, i) => <Cell key={i} fill={d.avg_satisfaction < alerts.thresholds.satisfaction_min ? '#e76f51' : COLORS[4]} />)}
            </Bar>
          </BarChart>
        </ChartCard>

        <ChartCard title="Daily admissions and discharges" subtitle="Last 30 days of selected range" empty={!data.admissions.daily.length}>
          <LineChart data={data.admissions.daily}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
            <XAxis dataKey="date" fontSize={11} tickFormatter={(d) => d.slice(5)} />
            <YAxis fontSize={12} />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="admissions" name="Admissions" stroke={COLORS[0]} strokeWidth={2} dot={false} />
            <Line type="monotone" dataKey="discharges" name="Discharges" stroke={COLORS[3]} strokeWidth={2} dot={false} />
          </LineChart>
        </ChartCard>
      </div>
    </div>
  );
}
