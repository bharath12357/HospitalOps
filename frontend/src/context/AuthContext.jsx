import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authApi, setCsrfToken } from '../api/api.js';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  const checkSession = useCallback(async () => {
    try {
      const data = await authApi.me();
      setCsrfToken(data.csrf_token);
      setUser(data.user);
    } catch {
      setCsrfToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    checkSession();
    const onExpired = () => {
      setCsrfToken(null);
      setUser(null);
    };
    window.addEventListener('auth:expired', onExpired);
    return () => window.removeEventListener('auth:expired', onExpired);
  }, [checkSession]);

  const login = async (email, password, portal) => {
    const data = await authApi.login({ email, password, portal });
    setCsrfToken(data.csrf_token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    try {
      await authApi.logout();
    } finally {
      setCsrfToken(null);
      setUser(null);
    }
  };

  const value = { user, loading, login, logout, isAdmin: user?.role === 'admin', refresh: checkSession };
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  return useContext(AuthContext);
}
