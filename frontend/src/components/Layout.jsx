import { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';
import logo from '../assets/logo.svg';

const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: '▦' },
  { to: '/patients', label: 'Patients', icon: '☺' },
  { to: '/admissions', label: 'Admissions', icon: '⊕' },
  { to: '/appointments', label: 'Appointments', icon: '◷' },
  { to: '/departments', label: 'Departments', icon: '▤' },
  { to: '/analytics', label: 'Analytics', icon: '◔' },
  { to: '/reports', label: 'Reports', icon: '⇩' },
  { to: '/users', label: 'Users', icon: '⚙', admin: true },
  { to: '/profile', label: 'Profile', icon: '◉' },
];

export default function Layout() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate(isAdmin ? '/admin/login' : '/login', { replace: true });
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div className="brand">
          <img src={logo} alt="" width="34" height="34" />
          <div>
            <strong>HospitalOps</strong>
            <span>Operations Analytics</span>
          </div>
        </div>
        <nav>
          {NAV.filter((n) => !n.admin || isAdmin).map((n) => (
            <NavLink key={n.to} to={n.to} onClick={() => setOpen(false)} className={({ isActive }) => (isActive ? 'active' : '')}>
              <span className="nav-icon" aria-hidden="true">{n.icon}</span>
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">Synthetic data only.<br />Educational demo — not medical advice.</div>
      </aside>
      {open && <div className="backdrop" onClick={() => setOpen(false)} />}

      <div className="main">
        <header className="topbar">
          <button className="menu-btn" onClick={() => setOpen(!open)} aria-label="Toggle menu">☰</button>
          <div className="topbar-title">{isAdmin ? 'Administrator Workspace' : 'Analyst Workspace'}</div>
          <div className="topbar-user">
            <span className={`role-badge ${user?.role}`}>{user?.role === 'admin' ? 'Admin' : 'Analyst'}</span>
            <span className="user-name">{user?.full_name}</span>
            <button className="btn btn-outline btn-sm" onClick={handleLogout}>Logout</button>
          </div>
        </header>
        <main className="content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
