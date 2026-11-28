import { ResponsiveContainer } from 'recharts';

export const COLORS = ['#13315c', '#2a6f97', '#61a5c2', '#e07a5f', '#81b29a', '#f2cc8f', '#8d99ae', '#3d405b', '#b56576', '#6d597a'];
export const STATUS_COLORS = { Completed: '#2a9d8f', Cancelled: '#e76f51', 'No-Show': '#f4a261', Scheduled: '#457b9d' };

export default function ChartCard({ title, subtitle, children, height = 280, empty }) {
  return (
    <div className="card chart-card">
      <div className="chart-head">
        <h3>{title}</h3>
        {subtitle && <span className="muted small">{subtitle}</span>}
      </div>
      {empty ? (
        <div className="chart-empty">No data for the selected filters.</div>
      ) : (
        <div style={{ width: '100%', height }}>
          <ResponsiveContainer>{children}</ResponsiveContainer>
        </div>
      )}
    </div>
  );
}
