import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';

export default function Profile() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();
  const out = async () => {
    await logout();
    navigate(isAdmin ? '/admin/login' : '/login', { replace: true });
  };
  return (
    <div className="page">
      <div className="page-head"><div><h1>Profile</h1><p className="muted">Your account details.</p></div></div>
      <div className="card profile-card">
        <div className="avatar">{user.full_name.split(' ').map((w) => w[0]).slice(0, 2).join('').toUpperCase()}</div>
        <dl className="profile-list">
          <div><dt>Full name</dt><dd>{user.full_name}</dd></div>
          <div><dt>Email</dt><dd>{user.email}</dd></div>
          <div><dt>Role</dt><dd><span className={`role-badge ${user.role}`}>{isAdmin ? 'Administrator' : 'Analyst (User)'}</span></dd></div>
          <div><dt>Member since</dt><dd>{user.created_at}</dd></div>
          <div><dt>Last login</dt><dd>{user.last_login || '—'}</dd></div>
        </dl>
        <div className="perm-box">
          <h4>Your permissions</h4>
          <ul>
            <li>View dashboards, analytics, departments and reports</li>
            <li>Add and edit patients; create and update appointments</li>
            {isAdmin ? (
              <>
                <li>Create admissions and discharge patients</li>
                <li>Delete patients without linked records</li>
                <li>View all user accounts and simulate live activity</li>
              </>
            ) : <li className="muted">Admission management, deletes and user list are admin-only</li>}
          </ul>
        </div>
        <button className="btn btn-outline" onClick={out}>Logout</button>
      </div>
    </div>
  );
}
