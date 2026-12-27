import { createContext, useContext, useState, type ReactNode } from 'react';
import {
  clearAuthStorage,
  getStoredToken,
  getStoredUser,
  setAuthStorage,
} from '../services/api';
import type { UserSummary } from '../types';

interface AuthCtx {
  user: UserSummary | null;
  token: string | null;
  loginSuccess: (token: string, user: UserSummary) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthCtx>({
  user: null,
  token: null,
  loginSuccess: () => undefined,
  logout: () => undefined,
});

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getStoredToken());
  const [user, setUser] = useState<UserSummary | null>(() => getStoredUser<UserSummary>());

  const loginSuccess = (newToken: string, newUser: UserSummary) => {
    setAuthStorage(newToken, newUser);
    setToken(newToken);
    setUser(newUser);
  };

  const logout = () => {
    clearAuthStorage();
    setToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, token, loginSuccess, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
