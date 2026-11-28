import { Link } from 'react-router-dom';

export default function NotFound() {
  return (
    <div className="auth-page">
      <div className="auth-card center">
        <h1 className="big-404">404</h1>
        <h2>Page not found</h2>
        <p className="muted">The page you are looking for does not exist.</p>
        <Link className="btn btn-primary" to="/dashboard">Go to dashboard</Link>
      </div>
    </div>
  );
}
