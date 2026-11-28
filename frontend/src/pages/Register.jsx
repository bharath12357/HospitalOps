import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { authApi, errorMessage } from '../api/api.js';
import Message from '../components/Message.jsx';
import logo from '../assets/logo.svg';

const EMAIL_RE = /^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$/;

export default function Register() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ full_name: '', email: '', password: '', confirm_password: '', role: 'analyst' });
  const [errors, setErrors] = useState({});
  const [serverError, setServerError] = useState('');
  const [success, setSuccess] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const validate = () => {
    const e = {};
    if (form.full_name.trim().length < 2) e.full_name = 'Full name must be at least 2 characters.';
    if (!EMAIL_RE.test(form.email.trim())) e.email = 'Enter a valid email address.';
    if (form.password.length < 8 || !/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) {
      e.password = 'At least 8 characters with letters and numbers.';
    }
    if (form.confirm_password !== form.password) e.confirm_password = 'Passwords do not match.';
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    setServerError('');
    if (!validate()) return;
    setSubmitting(true);
    try {
      const res = await authApi.register({ ...form, email: form.email.trim(), full_name: form.full_name.trim() });
      setSuccess(res.message || 'Registration successful.');
      setTimeout(() => navigate('/login', { state: { registered: true } }), 1200);
    } catch (err) {
      setServerError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-brand">
          <img src={logo} alt="" width="44" height="44" />
          <div>
            <h1>HospitalOps</h1>
            <p>Create an analyst account</p>
          </div>
        </div>
        <Message type="success">{success}</Message>
        <Message type="error">{serverError}</Message>
        <form onSubmit={submit} noValidate>
          <label className="field">
            Full name
            <input value={form.full_name} onChange={set('full_name')} autoComplete="name" />
            {errors.full_name && <span className="field-error">{errors.full_name}</span>}
          </label>
          <label className="field">
            Email
            <input type="email" value={form.email} onChange={set('email')} autoComplete="email" />
            {errors.email && <span className="field-error">{errors.email}</span>}
          </label>
          <label className="field">
            Password
            <div className="password-wrap">
              <input type={showPassword ? 'text' : 'password'} value={form.password} onChange={set('password')} autoComplete="new-password" />
              <button type="button" className="toggle-pw" onClick={() => setShowPassword(!showPassword)}>{showPassword ? 'Hide' : 'Show'}</button>
            </div>
            {errors.password && <span className="field-error">{errors.password}</span>}
          </label>
          <label className="field">
            Confirm password
            <input type={showPassword ? 'text' : 'password'} value={form.confirm_password} onChange={set('confirm_password')} autoComplete="new-password" />
            {errors.confirm_password && <span className="field-error">{errors.confirm_password}</span>}
          </label>
          <label className="field">
            Role
            <select value={form.role} onChange={set('role')}>
              <option value="analyst">Analyst (User)</option>
            </select>
            <span className="muted small">Administrator accounts cannot be self-registered.</span>
          </label>
          <button type="submit" className="btn btn-primary btn-block" disabled={submitting}>
            {submitting ? 'Creating account…' : 'Register'}
          </button>
        </form>
        <p className="auth-switch">Already have an account? <Link to="/login">Log in</Link></p>
        <p className="disclaimer">All data is synthetic and fictitious. Not for medical use.</p>
      </div>
    </div>
  );
}
