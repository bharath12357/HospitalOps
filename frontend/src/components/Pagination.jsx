export default function Pagination({ page, totalPages, total, onPage }) {
  return (
    <div className="pagination">
      <span className="muted">
        Page {page} of {totalPages} · {total.toLocaleString()} records
      </span>
      <div>
        <button className="btn btn-outline btn-sm" disabled={page <= 1} onClick={() => onPage(1)}>« First</button>
        <button className="btn btn-outline btn-sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>‹ Prev</button>
        <button className="btn btn-outline btn-sm" disabled={page >= totalPages} onClick={() => onPage(page + 1)}>Next ›</button>
        <button className="btn btn-outline btn-sm" disabled={page >= totalPages} onClick={() => onPage(totalPages)}>Last »</button>
      </div>
    </div>
  );
}
