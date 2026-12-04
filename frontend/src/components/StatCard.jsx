export default function StatCard({ title, value, note }) {
  return (
    <div className="stat">
      <span className="stat-title">{title}</span>
      <strong className="stat-value">{value}</strong>
      {note && <span className="stat-note">{note}</span>}
    </div>
  );
}
