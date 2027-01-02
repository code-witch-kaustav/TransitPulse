export const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1';

const TOKEN_KEY = 'buspay_merchant_token';
const REFRESH_TOKEN_KEY = 'buspay_merchant_refresh_token';
const USER_KEY = 'buspay_merchant_user';
const AUTH_EVENT = 'buspay:auth-changed';

export interface MerchantUser {
  user_id: string;
  email: string;
  full_name: string;
  role: 'passenger' | 'merchant' | 'admin';
}

function emitAuthChanged(): void {
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new Event(AUTH_EVENT));
  }
}

export function onMerchantAuthChanged(listener: () => void): () => void {
  window.addEventListener(AUTH_EVENT, listener);
  return () => window.removeEventListener(AUTH_EVENT, listener);
}

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const getRefreshToken = () => localStorage.getItem(REFRESH_TOKEN_KEY);

export const getUser = (): MerchantUser | null => {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as MerchantUser) : null;
  } catch {
    return null;
  }
};

export const saveAuth = (token: string, user: MerchantUser, refreshToken?: string | null) => {
  localStorage.setItem(TOKEN_KEY, token);
  if (refreshToken) localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
  emitAuthChanged();
};

export const clearAuth = () => {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  emitAuthChanged();
};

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

export async function refreshMerchantToken(): Promise<string | null> {
  if (refreshInFlight) return refreshInFlight;

  const refreshToken = getRefreshToken();
  if (!refreshToken || isJwtExpired(refreshToken, 10)) {
    clearAuth();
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
        clearAuth();
        return null;
      }
      const data = (await resp.json()) as {
        access_token: string;
        refresh_token?: string;
        user: MerchantUser;
      };
      if (data.user.role !== 'merchant' && data.user.role !== 'admin') {
        clearAuth();
        return null;
      }
      saveAuth(data.access_token, data.user, data.refresh_token ?? refreshToken);
      return data.access_token;
    } catch {
      return null;
    } finally {
      refreshInFlight = null;
    }
  })();

  return refreshInFlight;
}

export async function merchantFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const bypassAuth = path.startsWith('/auth/login') || path.startsWith('/auth/refresh');
  let token = getToken();
  if (!bypassAuth && token && isJwtExpired(token)) {
    token = await refreshMerchantToken();
  }

  const doFetch = (bearer: string | null) => {
    const headers = new Headers(options.headers);
    if (options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
    if (bearer) headers.set('Authorization', `Bearer ${bearer}`);
    return fetch(`${API_BASE}${path}`, { ...options, headers });
  };

  let resp = await doFetch(token);
  if (resp.status === 401 && !bypassAuth) {
    const refreshed = await refreshMerchantToken();
    if (refreshed) {
      resp = await doFetch(refreshed);
    } else if (getToken()) {
      clearAuth();
    }
  }

  if (!resp.ok) {
    let msg = `Error ${resp.status}`;
    try {
      const data = await resp.json();
      msg = data?.error?.message ?? data?.detail ?? msg;
    } catch {
      /* noop */
    }
    throw new Error(msg);
  }
  return (await resp.json()) as T;
}

export function formatINR(val: string | number | null | undefined): string {
  const n = Number(val ?? 0);
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: n % 1 === 0 ? 0 : 2,
  }).format(n);
}

export function formatIST(iso: string): string {
  return new Date(iso).toLocaleString('en-IN', {
    timeZone: 'Asia/Kolkata',
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
    hour12: true,
  });
}
