import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import ProtectedRoute from './components/ProtectedRoute.jsx';
import { useAuth } from './context/AuthContext.jsx';
import Admissions from './pages/Admissions.jsx';
import Analytics from './pages/Analytics.jsx';
import Appointments from './pages/Appointments.jsx';
import Dashboard from './pages/Dashboard.jsx';
import Departments from './pages/Departments.jsx';
import Login from './pages/Login.jsx';
import NotFound from './pages/NotFound.jsx';
import Patients from './pages/Patients.jsx';
import Profile from './pages/Profile.jsx';
import Register from './pages/Register.jsx';
import Reports from './pages/Reports.jsx';
import Users from './pages/Users.jsx';
import Loader from './components/Loader.jsx';

function PublicOnly({ children }) {
  const { user, loading } = useAuth();
  if (loading) return <Loader full />;
  return user ? <Navigate to="/dashboard" replace /> : children;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<PublicOnly><Login portal="user" /></PublicOnly>} />
      <Route path="/admin/login" element={<PublicOnly><Login portal="admin" /></PublicOnly>} />
      <Route path="/register" element={<PublicOnly><Register /></PublicOnly>} />

      <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/patients" element={<Patients />} />
        <Route path="/admissions" element={<Admissions />} />
        <Route path="/appointments" element={<Appointments />} />
        <Route path="/departments" element={<Departments />} />
        <Route path="/analytics" element={<Analytics />} />
        <Route path="/reports" element={<Reports />} />
        <Route path="/profile" element={<Profile />} />
        <Route path="/users" element={<ProtectedRoute roles={['admin']}><Users /></ProtectedRoute>} />
      </Route>

      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
