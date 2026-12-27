export const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? 'http://localhost:8000/api/v1';

const TOKEN_KEY = 'buspay_merchant_token';
const USER_KEY = 'buspay_merchant_user';

export interface MerchantUser {
  user_id: string;
  email: string;
  full_name: string;
  role: 'passenger' | 'merchant' | 'admin';
}

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const getUser = (): MerchantUser | null => {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as MerchantUser) : null;
  } catch {
    return null;
  }
};
export const saveAuth = (token: string, user: MerchantUser) => {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
};
export const clearAuth = () => {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
};

export async function merchantFetch<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers = new Headers(options.headers);
  if (options.body && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  if (token) headers.set('Authorization', `Bearer ${token}`);
  const resp = await fetch(`${API_BASE}${path}`, { ...options, headers });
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
