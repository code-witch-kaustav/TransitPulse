import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import {
  clearAuthStorage,
  getStoredRefreshToken,
  getStoredToken,
  getStoredUser,
  isJwtExpired,
  onAuthChanged,
  refreshAccessToken,
  setAuthStorage,
} from '../services/api';
import type { UserSummary } from '../types';

interface AuthCtx {
  user: UserSummary | null;
  token: string | null;
  loginSuccess: (token: string, user: UserSummary, refreshToken?: string | null) => void;
  logout: () => void;
}

const AuthContext = createContext<AuthCtx>({
  user: null,
  token: null,
  loginSuccess: () => undefined,
  logout: () => undefined,
});

function readValidInitialSession(): { token: string | null; user: UserSummary | null } {
  const tok = getStoredToken();
  const refresh = getStoredRefreshToken();
  const usr = getStoredUser<UserSummary>();
  if (tok && !isJwtExpired(tok)) {
    return { token: tok, user: usr };
  }
  if (refresh && !isJwtExpired(refresh, 10)) {
    return { token: tok, user: usr };
  }
  // Both access and refresh tokens are missing/expired: clear stale cache right away.
  if (tok || usr || refresh) {
    localStorage.removeItem('yatrabus_access_token');
    localStorage.removeItem('yatrabus_refresh_token');
    localStorage.removeItem('yatrabus_user');
  }
  return { token: null, user: null };
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<{ token: string | null; user: UserSummary | null }>(
    readValidInitialSession
  );

  useEffect(() => {
    const sync = () => {
      setSession({
        token: getStoredToken(),
        user: getStoredUser<UserSummary>(),
      });
    };
    const unsubscribe = onAuthChanged(sync);

    // If access token is expired on page load but refresh token is valid, refresh silently.
    const tok = getStoredToken();
    const refresh = getStoredRefreshToken();
    if (isJwtExpired(tok) && refresh && !isJwtExpired(refresh, 10)) {
      void refreshAccessToken();
    }

    return unsubscribe;
  }, []);

  const loginSuccess = (newToken: string, newUser: UserSummary, refreshToken?: string | null) => {
    setAuthStorage(newToken, newUser, refreshToken);
    setSession({ token: newToken, user: newUser });
  };

  const logout = () => {
    clearAuthStorage();
    setSession({ token: null, user: null });
  };

  return (
    <AuthContext.Provider value={{ user: session.user, token: session.token, loginSuccess, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
