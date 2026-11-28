export default function Message({ type = 'error', children, onClose }) {
  if (!children) return null;
  return (
    <div className={`message message-${type}`} role={type === 'error' ? 'alert' : 'status'}>
      <span>{children}</span>
      {onClose && (
        <button className="message-close" onClick={onClose} aria-label="Dismiss">×</button>
      )}
    </div>
  );
}
