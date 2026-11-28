import { useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { errorMessage } from '../api/api.js';
import Message from '../components/Message.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import logo from '../assets/logo.svg';

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/;

// One component, two separate login pages:
//   /login        -> portal="user"  (Analyst / User Login)
//   /admin/login  -> portal="admin" (Administrator Login)
export default function Login({ portal = 'user' }) {
  const isAdminPortal = portal === 'admin';
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [form, setForm] = useState({ email: '', password: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const registered = location.state?.registered;

  const validate = () => {
    const e = {};
    if (!form.email.trim()) e.email = 'Email is required.';
    else if (!EMAIL_RE.test(form.email.trim())) e.email = 'Enter a valid email address.';
    if (!form.password) e.password = 'Password is required.';
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    setServerError('');
    if (!validate()) return;
    setSubmitting(true);
    try {
      await login(form.email.trim(), form.password, portal);
      navigate(location.state?.from || '/dashboard', { replace: true });
    } catch (err) {
      setServerError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className={`auth-page ${isAdminPortal ? 'auth-admin' : ''}`}>
      <div className="auth-card">
        <div className="auth-brand">
          <img src={logo} alt="" width="44" height="44" />
          <div>
            <h1>HospitalOps</h1>
            <p>Hospital Operations &amp; Patient Analytics</p>
          </div>
        </div>

        <div className="portal-tabs" role="tablist">
          <NavLink to="/login" className={({ isActive }) => (isActive ? 'active' : '')}>User Login</NavLink>
          <NavLink to="/admin/login" className={({ isActive }) => (isActive ? 'active' : '')}>Admin Login</NavLink>
        </div>

        <h2>{isAdminPortal ? 'Administrator sign in' : 'Analyst / user sign in'}</h2>
        <p className="muted small">
          {isAdminPortal
            ? 'For hospital administrators. Admin accounts are created by the system owner.'
            : 'For analysts and staff users. New here? Create an account below.'}
        </p>

        {registered && <Message type="success">Registration successful. Please log in.</Message>}
        <Message type="error">{serverError}</Message>

        <form onSubmit={submit} noValidate>
          <label className="field">
            Email
            <input type="email" autoComplete="username" value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              placeholder={isAdminPortal ? 'admin@hospitalops.local' : 'you@example.com'} />
            {errors.email && <span className="field-error">{errors.email}</span>}
          </label>
          <label className="field">
            Password
            <div className="password-wrap">
              <input type={showPassword ? 'text' : 'password'} autoComplete="current-password" value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })} />
              <button type="button" className="toggle-pw" onClick={() => setShowPassword(!showPassword)}>
                {showPassword ? 'Hide' : 'Show'}
              </button>
            </div>
            {errors.password && <span className="field-error">{errors.password}</span>}
          </label>
          <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
            {submitting ? 'Signing in…' : isAdminPortal ? 'Sign in as Admin' : 'Sign in'}
          </button>
        </form>

        {!isAdminPortal && (
          <p className="auth-switch">Don&apos;t have an account? <Link to="/register">Register</Link></p>
        )}
        {import.meta.env.DEV && (
          <div className="demo-creds">
            <strong>Local demo account</strong>
            {isAdminPortal ? (
              <span>admin@hospitalops.local / Admin@12345</span>
            ) : (
              <span>analyst@hospitalops.local / Analyst@12345</span>
            )}
          </div>
        )}
        <p className="disclaimer">All data is synthetic and fictitious. Not for medical use.</p>
      </div>
    </div>
  );
}
