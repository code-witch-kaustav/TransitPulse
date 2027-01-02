export const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1';
export const AI_BASE =
  (import.meta.env.VITE_AI_BASE_URL as string | undefined) ?? 'http://localhost:8001/api/v1';

const TOKEN_KEY = 'yatrabus_access_token';
const REFRESH_TOKEN_KEY = 'yatrabus_refresh_token';
const USER_KEY = 'yatrabus_user';
const AUTH_EVENT = 'yatrabus:auth-changed';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredRefreshToken(): string | null {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

function emitAuthChanged(): void {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new Event(AUTH_EVENT));
  }
}

export function onAuthChanged(listener: () => void): () => void {
  window.addEventListener(AUTH_EVENT, listener);
  return () => window.removeEventListener(AUTH_EVENT, listener);
}

export function setAuthStorage(token: string, user: unknown, refreshToken?: string | null): void {
  localStorage.setItem(TOKEN_KEY, token);
  if (refreshToken) {
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  }
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  emitAuthChanged();
}

export function clearAuthStorage(): void {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  emitAuthChanged();
}

export function getStoredUser<T>(): T | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

/** Returns true if a JWT is missing, malformed, or past `exp` (with safety skew). */
export function isJwtExpired(token: string | null, skewSeconds = 30): boolean {
  if (!token) return true;
  const parts = token.split('.');
  if (parts.length !== 3) return true;
  try {
    const b64 = parts[1].replace(/-/g, '+').replace(/_/g, '/');
    const padded = b64 + '='.repeat((4 - (b64.length % 4)) % 4);
    const payload = JSON.parse(atob(padded)) as { exp?: number };
    if (typeof payload.exp !== 'number') return true;
    return Date.now() >= (payload.exp - skewSeconds) * 1000;
  } catch {
    return true;
  }
}

let refreshInFlight: Promise<string | null> | null = null;

/** Single-flight refresh using stored refresh_token; clears stale auth if refresh fails. */
export async function refreshAccessToken(): Promise<string | null> {
  if (refreshInFlight) return refreshInFlight;

  const refreshToken = getStoredRefreshToken();
  if (!refreshToken || isJwtExpired(refreshToken, 10)) {
    clearAuthStorage();
    return null;
  }

  refreshInFlight = (async () => {
    try {
      const resp = await fetch(`${API_BASE}/auth/refresh`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!resp.ok) {
        clearAuthStorage();
        return null;
      }
      const data = (await resp.json()) as {
        access_token: string;
        refresh_token?: string;
        user: unknown;
      };
      setAuthStorage(data.access_token, data.user, data.refresh_token ?? refreshToken);
      return data.access_token;
    } catch {
      return null;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

/** Ensures a non-expired access token if the user has an active session (refreshes if needed). */
export async function ensureFreshAccessToken(): Promise<string | null> {
  const token = getStoredToken();
  if (token && !isJwtExpired(token)) return token;
  if (getStoredRefreshToken()) return refreshAccessToken();
  if (token) clearAuthStorage();
  return null;
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

function isAuthBypassPath(path: string): boolean {
  return (
    path.startsWith('/auth/login') ||
    path.startsWith('/auth/register') ||
    path.startsWith('/auth/refresh')
  );
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  baseUrl: string = API_BASE
): Promise<T> {
  const bypassAuth = baseUrl === API_BASE && isAuthBypassPath(path);
  let token = getStoredToken();
  if (!bypassAuth && token && isJwtExpired(token)) {
    token = await refreshAccessToken();
  }

  const doFetch = async (bearer: string | null) => {
    const headers = new Headers(options.headers);
    if (options.body && !headers.has('Content-Type')) {
      headers.set('Content-Type', 'application/json');
    }
    if (bearer && !headers.has('Authorization')) {
      headers.set('Authorization', `Bearer ${bearer}`);
    }
    return fetch(`${baseUrl}${path}`, { ...options, headers });
  };

  let resp = await doFetch(token);
  if (resp.status === 401 && !bypassAuth) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      resp = await doFetch(refreshed);
    } else if (getStoredToken()) {
      clearAuthStorage();
    }
  }

  if (!resp.ok) {
    let msg = `Request failed (${resp.status})`;
    try {
      const errBody = await resp.json();
      msg = errBody?.error?.message ?? errBody?.detail ?? msg;
    } catch {
      /* ignore parse error */
    }
    throw new ApiError(resp.status, msg);
  }
  if (resp.status === 204) {
    return undefined as T;
  }
  return (await resp.json()) as T;
}

export async function downloadAuthenticatedFile(path: string, fallbackName: string): Promise<void> {
  const token = await ensureFreshAccessToken();
  const doFetch = (bearer: string | null) => {
    const headers = new Headers();
    if (bearer) headers.set('Authorization', `Bearer ${bearer}`);
    return fetch(`${API_BASE}${path}`, { headers });
  };
  let resp = await doFetch(token);
  if (resp.status === 401) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      resp = await doFetch(refreshed);
    }
  }
  if (!resp.ok) {
    throw new ApiError(resp.status, `Download failed (${resp.status})`);
  }
  const blob = await resp.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = fallbackName;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
