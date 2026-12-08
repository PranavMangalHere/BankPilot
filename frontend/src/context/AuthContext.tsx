import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { authApi, getToken, setToken, type User } from '../services/api';
import { AuthContext } from './auth-context';

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  // Only "loading" if there is a stored token to validate.
  const [loading, setLoading] = useState<boolean>(() => !!getToken());

  // Restore the session on first load.
  useEffect(() => {
    if (!getToken()) return;
    authApi
      .me()
      .then(setUser)
      .catch(() => setToken(null))
      .finally(() => setLoading(false));
  }, []);

  const login = useCallback(async (email: string, password: string) => {
    const { access_token } = await authApi.login({ email, password });
    setToken(access_token);
    try {
      setUser(await authApi.me());
    } catch (err) {
      setToken(null);
      throw err;
    }
  }, []);

  const signup = useCallback(
    async (email: string, phone: string, password: string) => {
      await authApi.signup({ email, phone, password });
      await login(email, password);
    },
    [login],
  );

  const logout = useCallback(() => {
    setToken(null);
    setUser(null);
  }, []);

  const value = useMemo(
    () => ({ user, loading, login, signup, logout }),
    [user, loading, login, signup, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
