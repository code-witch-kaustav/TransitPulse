import { Eye, EyeOff } from 'lucide-react';
import { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { apiRequest } from '../services/api';
import { useAuth } from '../store/AuthContext';
import type { UserSummary } from '../types';

interface AuthResp {
  access_token: string;
  refresh_token?: string;
  user: UserSummary;
}

export function AuthPage() {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [fullName, setFullName] = useState('');
  const [phone, setPhone] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const { loginSuccess } = useAuth();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const next = params.get('next') ?? '/';

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const path = mode === 'login' ? '/auth/login' : '/auth/register';
      const body = mode === 'login' ? { email, password } : { email, password, full_name: fullName, phone };
      const res = await apiRequest<AuthResp>(path, { method: 'POST', body: JSON.stringify(body) });
      loginSuccess(res.access_token, res.user, res.refresh_token);
      navigate(next);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mx-auto max-w-md px-4 py-12">
      <div className="rounded-2xl border border-[#C2C7D1] bg-white p-6 shadow-sm">
        <div className="mb-5 grid grid-cols-2 rounded-xl bg-[#EFF4FF] p-1 text-xs font-bold">
          <button
            type="button"
            onClick={() => setMode('login')}
            className={`rounded-lg py-2 ${mode === 'login' ? 'bg-white text-[#00355F] shadow-sm' : 'text-[#42474F]'}`}
          >
            Login
          </button>
          <button
            type="button"
            onClick={() => setMode('register')}
            className={`rounded-lg py-2 ${mode === 'register' ? 'bg-white text-[#00355F] shadow-sm' : 'text-[#42474F]'}`}
          >
            Create Account
          </button>
        </div>

        <form onSubmit={submit} className="space-y-3 text-sm">
          {mode === 'register' && (
            <>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#42474F]">Full Name</label>
                <input required value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full rounded-xl border border-[#C2C7D1] px-3 py-2" />
              </div>
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#42474F]">Phone (optional)</label>
                <input value={phone} onChange={(e) => setPhone(e.target.value)} className="w-full rounded-xl border border-[#C2C7D1] px-3 py-2" />
              </div>
            </>
          )}
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#42474F]">Email</label>
            <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-xl border border-[#C2C7D1] px-3 py-2" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-[#42474F]">Password</label>
            <div className="relative">
              <input
                required
                type={showPassword ? 'text' : 'password'}
                minLength={mode === 'register' ? 8 : 1}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-xl border border-[#C2C7D1] py-2 pl-3 pr-10"
              />
              <button
                type="button"
                onClick={() => setShowPassword((prev) => !prev)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
                title={showPassword ? 'Hide password' : 'Show password'}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded-md p-1 text-[#42474F] hover:bg-[#EFF4FF] hover:text-[#00355F]"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>
          {error && <p className="text-xs font-medium text-[#BA1A1A]">{error}</p>}
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-xl bg-[#00355F] py-2.5 text-sm font-bold text-white hover:bg-[#0F4C81] disabled:opacity-50"
          >
            {busy ? 'Please wait…' : mode === 'login' ? 'Sign In' : 'Create Passenger Account'}
          </button>
        </form>
      </div>
    </div>
  );
}
