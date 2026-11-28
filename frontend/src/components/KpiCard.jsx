export default function KpiCard({ label, value, unit, hint, tone = 'default' }) {
  const shown = value === null || value === undefined ? '—' : typeof value === 'number' ? value.toLocaleString() : value;
  return (
    <div className={`kpi-card tone-${tone}`}>
      <div className="kpi-label">{label}</div>
      <div className="kpi-value">
        {shown}
        {unit && value !== null && value !== undefined && <span className="kpi-unit">{unit}</span>}
      </div>
      {hint && <div className="kpi-hint">{hint}</div>}
    </div>
  );
}
