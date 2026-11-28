import axios from 'axios';

// All requests go to /api (proxied to Flask by Vite). Cookies are sent automatically.
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  withCredentials: true,
  timeout: 30000,
});

let csrfToken = null;
export function setCsrfToken(token) {
  csrfToken = token;
}

api.interceptors.request.use((config) => {
  const method = (config.method || 'get').toLowerCase();
  if (csrfToken && ['post', 'put', 'patch', 'delete'].includes(method)) {
    config.headers['X-CSRF-Token'] = csrfToken;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (err) => {
    const url = err?.config?.url || '';
    if (err?.response?.status === 401 && !url.includes('/auth/')) {
      window.dispatchEvent(new Event('auth:expired'));
    }
    return Promise.reject(err);
  }
);

export function errorMessage(err) {
  if (err?.response?.data?.error) return err.response.data.error;
  if (err?.request && !err.response) {
    return 'Cannot reach the server. Make sure the Flask backend is running on http://127.0.0.1:5000';
  }
  return err?.message || 'Something went wrong.';
}

// Remove empty filter values before sending query params
export function cleanParams(params = {}) {
  return Object.fromEntries(Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined));
}

const get = (url, params) => api.get(url, { params: cleanParams(params) }).then((r) => r.data.data);

export const authApi = {
  me: () => api.get('/auth/me').then((r) => r.data.data),
  login: (payload) => api.post('/auth/login', payload).then((r) => r.data.data),
  register: (payload) => api.post('/auth/register', payload).then((r) => r.data),
  logout: () => api.post('/auth/logout').then((r) => r.data),
  users: () => get('/auth/users'),
};

export const dashboardApi = {
  summary: (f) => get('/dashboard/summary', f),
  admissions: (f) => get('/dashboard/admissions', f),
  bedOccupancy: (f) => get('/dashboard/bed-occupancy', f),
  appointments: (f) => get('/dashboard/appointments', f),
  departments: (f) => get('/dashboard/departments', f),
  simulate: () => api.post('/dashboard/simulate').then((r) => r.data),
};

export const patientsApi = {
  list: (p) => get('/patients', p),
  get: (id) => get(`/patients/${id}`),
  create: (body) => api.post('/patients', body).then((r) => r.data),
  update: (id, body) => api.put(`/patients/${id}`, body).then((r) => r.data),
  remove: (id) => api.delete(`/patients/${id}`).then((r) => r.data),
};

export const admissionsApi = {
  list: (p) => get('/admissions', p),
  get: (id) => get(`/admissions/${id}`),
  create: (body) => api.post('/admissions', body).then((r) => r.data),
  discharge: (id, body) => api.put(`/admissions/${id}/discharge`, body).then((r) => r.data),
};

export const appointmentsApi = {
  list: (p) => get('/appointments', p),
  create: (body) => api.post('/appointments', body).then((r) => r.data),
  update: (id, body) => api.put(`/appointments/${id}`, body).then((r) => r.data),
};

export const departmentsApi = {
  list: (f) => get('/departments', f),
};

export const analyticsApi = {
  departmentPerformance: (f) => get('/analytics/department-performance', f),
  lengthOfStay: (f) => get('/analytics/length-of-stay', f),
  satisfaction: (f) => get('/analytics/patient-satisfaction', f),
  readmissions: (f) => get('/analytics/readmissions', f),
  waitingTime: (f) => get('/analytics/waiting-time', f),
  patientFlow: (f) => get('/analytics/patient-flow', f),
};

export const reportsApi = {
  list: (f) => get('/reports', f),
  download: async (key, format, filters) => {
    const res = await api.get(`/reports/${key}`, { params: cleanParams({ ...filters, format }), responseType: 'blob' });
    const disposition = res.headers['content-disposition'] || '';
    const match = disposition.match(/filename="?([^"]+)"?/);
    const filename = match ? match[1] : `hospitalops_${key}.${format}`;
    const url = URL.createObjectURL(res.data);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    return filename;
  },
};

export default api;
