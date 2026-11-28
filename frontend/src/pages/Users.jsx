import { useEffect, useState } from 'react';
import { authApi, errorMessage } from '../api/api.js';
import Loader from '../components/Loader.jsx';
import Message from '../components/Message.jsx';

export default function Users() {
  const [users, setUsers] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => { authApi.users().then(setUsers).catch((e) => setError(errorMessage(e))); }, []);
  if (error) return <Message>{error}</Message>;
  if (!users) return <Loader />;
  return (
    <div className="page">
      <div className="page-head"><div><h1>Users</h1><p className="muted">Admin only. Passwords are stored as secure hashes and never shown.</p></div></div>
      <div className="card table-card">
        <div className="table-scroll">
          <table className="table">
            <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Role</th><th>Created</th><th>Last login</th></tr></thead>
            <tbody>
              {users.map((u) => (
                <tr key={u.user_id}>
                  <td>{u.user_id}</td><td>{u.full_name}</td><td>{u.email}</td>
                  <td><span className={`role-badge ${u.role}`}>{u.role}</span></td><td>{u.created_at}</td><td>{u.last_login || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
