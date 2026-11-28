import { useEffect, useState } from 'react';
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Tooltip, XAxis, YAxis,
} from 'recharts';
import { analyticsApi, dashboardApi, errorMessage } from '../api/api.js';
import ChartCard, { COLORS } from '../components/ChartCard.jsx';
import FilterBar from '../components/FilterBar.jsx';
import Loader from '../components/Loader.jsx';
import Message from '../components/Message.jsx';

const EMPTY = { start_date: '', end_date: '', department_id: '' };

export default function Analytics() {
  const [filters, setFilters] = useState(EMPTY);
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setLoading(true);
    Promise.all([
      analyticsApi.departmentPerformance(filters), analyticsApi.lengthOfStay(filters), analyticsApi.satisfaction(filters),
      analyticsApi.readmissions(filters), analyticsApi.waitingTime(filters), analyticsApi.patientFlow(filters),
      dashboardApi.bedOccupancy(filters),
    ])
      .then(([perf, los, sat, readmit, wait, flow, beds]) => { setData({ perf, los, sat, readmit, wait, flow, beds }); setError(''); })
      .catch((e) => setError(errorMessage(e)))
      .finally(() => setLoading(false));
  }, [filters]);

  return (
    <div className="page">
      <div className="page-head">
        <div><h1>Analytics</h1><p className="muted">Department comparison, bed occupancy, patient flow, waiting time, length of stay and patient experience.</p></div>
      </div>
      <FilterBar value={filters} onChange={setFilters} />
      <Message>{error}</Message>
      {loading && !data && <Loader />}
      {data && (
        <>
          <div className="card table-card">
            <h3>Department comparison &amp; efficiency ranking</h3>
            <p className="muted small">Efficiency score = average of satisfaction/5, (1 − wait/max wait) and (1 − LOS/max LOS), × 100.</p>
            <div className="table-scroll">
              <table className="table">
                <thead><tr><th>Rank</th><th>Department</th><th>Admissions</th><th>Occupancy</th><th>Avg wait</th><th>Avg LOS</th><th>Satisfaction</th><th>Readmission</th><th>Cancellation</th><th>Score</th></tr></thead>
                <tbody>
                  {data.perf.map((d) => (
                    <tr key={d.department_id}>
                      <td><strong>#{d.efficiency_rank}</strong></td><td>{d.department_name}</td><td>{d.admissions.toLocaleString()}</td>
                      <td className={d.occupancy_pct > 85 ? 'cell-bad' : ''}>{d.occupancy_pct}%</td>
                      <td className={d.avg_wait_min > data.wait.threshold_min ? 'cell-bad' : ''}>{d.avg_wait_min ?? '—'} min</td>
                      <td>{d.avg_los ?? '—'}</td><td className={d.avg_satisfaction < 3.5 ? 'cell-bad' : ''}>{d.avg_satisfaction ?? '—'}</td>
                      <td>{d.readmission_pct}%</td><td>{d.past_appointments ? `${d.cancellation_pct}%` : 'n/a'}</td><td>{d.efficiency_score ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="chart-grid">
            <ChartCard title="Bed occupancy over time" subtitle={data.beds.peak ? `Peak ${data.beds.peak.occupancy_pct}% on ${data.beds.peak.date}` : ''} empty={!data.beds.daily.length}>
              <AreaChart data={data.beds.daily}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
                <XAxis dataKey="date" fontSize={11} tickFormatter={(d) => d.slice(5)} minTickGap={24} />
                <YAxis domain={[0, 100]} unit="%" fontSize={12} />
                <Tooltip />
                <Area type="monotone" dataKey="occupancy_pct" name="Occupancy %" stroke={COLORS[0]} fill="#cfe0f1" />
              </AreaChart>
            </ChartCard>

            <ChartCard title="Patient flow" subtitle="Daily admissions vs discharges" empty={!data.flow.daily.length}>
              <LineChart data={data.flow.daily}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
                <XAxis dataKey="date" fontSize={11} tickFormatter={(d) => d.slice(5)} />
                <YAxis fontSize={12} />
                <Tooltip /><Legend />
                <Line dataKey="admissions" name="Admissions" stroke={COLORS[0]} strokeWidth={2} dot={false} />
                <Line dataKey="discharges" name="Discharges" stroke={COLORS[3]} strokeWidth={2} dot={false} />
              </LineChart>
            </ChartCard>

            <ChartCard title="Waiting time distribution" subtitle={`Overall average ${data.wait.overall_avg_wait_min ?? '—'} min`} empty={!data.wait.distribution.length}>
              <BarChart data={data.wait.distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
                <XAxis dataKey="bucket" fontSize={12} /><YAxis fontSize={12} /><Tooltip />
                <Bar dataKey="admissions" name="Admissions" fill={COLORS[1]} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ChartCard>

            <ChartCard title="Waiting time by admission type" empty={!data.wait.admissions_by_type.length}>
              <BarChart data={data.wait.admissions_by_type}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
                <XAxis dataKey="admission_type" fontSize={12} /><YAxis fontSize={12} /><Tooltip />
                <Bar dataKey="avg_wait_min" name="Avg wait (min)" fill={COLORS[2]} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ChartCard>

            <ChartCard title="Length of stay distribution" subtitle={`Overall average ${data.los.overall_avg_los ?? '—'} days`} empty={!data.los.distribution.length}>
              <BarChart data={data.los.distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
                <XAxis dataKey="bucket" fontSize={12} /><YAxis fontSize={12} /><Tooltip />
                <Bar dataKey="discharges" name="Discharges" fill={COLORS[7]} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ChartCard>

            <ChartCard title="Average LOS by admission type" empty={!data.los.by_admission_type.length}>
              <BarChart data={data.los.by_admission_type}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
                <XAxis dataKey="admission_type" fontSize={12} /><YAxis fontSize={12} /><Tooltip />
                <Bar dataKey="avg_los" name="Avg LOS (days)" fill={COLORS[0]} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ChartCard>

            <ChartCard title="Satisfaction score distribution" subtitle={`Average ${data.sat.overall.avg_score ?? '—'} from ${data.sat.overall.responses} responses`} empty={!data.sat.distribution.length}>
              <BarChart data={data.sat.distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
                <XAxis dataKey="score" fontSize={12} /><YAxis fontSize={12} /><Tooltip />
                <Bar dataKey="responses" name="Responses" radius={[4, 4, 0, 0]}>
                  {data.sat.distribution.map((d, i) => <Cell key={i} fill={d.score <= 2 ? '#e76f51' : d.score === 3 ? '#f2cc8f' : '#81b29a'} />)}
                </Bar>
              </BarChart>
            </ChartCard>

            <ChartCard title="Monthly satisfaction & readmission trend" empty={!data.sat.monthly.length}>
              <LineChart data={data.sat.monthly.map((m) => ({ ...m, readmission_pct: data.readmit.monthly.find((r) => r.month === m.month)?.readmission_pct }))}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e3e8ef" />
                <XAxis dataKey="month" fontSize={12} />
                <YAxis yAxisId="l" domain={[0, 5]} fontSize={12} />
                <YAxis yAxisId="r" orientation="right" unit="%" fontSize={12} />
                <Tooltip /><Legend />
                <Line yAxisId="l" dataKey="avg_score" name="Avg satisfaction" stroke={COLORS[4]} strokeWidth={2} />
                <Line yAxisId="r" dataKey="readmission_pct" name="30-day readmission %" stroke={COLORS[3]} strokeWidth={2} />
              </LineChart>
            </ChartCard>
          </div>
          <p className="muted small">Readmission definition: {data.readmit.definition} Overall: {data.readmit.overall.readmission_rate}% ({data.readmit.overall.readmissions} of {data.readmit.overall.index_admissions} discharges).</p>
        </>
      )}
    </div>
  );
}
