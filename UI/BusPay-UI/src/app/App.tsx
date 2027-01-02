import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  CreditCard,
  Eye,
  EyeOff,
  LayoutDashboard,
  LogOut,
  RefreshCw,
  RotateCcw,
  Search,
  ShieldAlert,
  Webhook,
  XCircle,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import {
  clearAuth,
  formatINR,
  formatIST,
  getRefreshToken,
  getToken,
  getUser,
  isJwtExpired,
  merchantFetch,
  onMerchantAuthChanged,
  refreshMerchantToken,
  saveAuth,
  type MerchantUser,
} from '../services/api';
import type { MerchantMetrics, PaymentTx, RefundItem, WebhookLog } from '../types';

type Tab = 'overview' | 'transactions' | 'refunds' | 'webhooks';

export function App() {
  const [user, setUser] = useState<MerchantUser | null>(() => {
    const tok = getToken();
    const refresh = getRefreshToken();
    const usr = getUser();
    if (tok && !isJwtExpired(tok)) return usr;
    if (refresh && !isJwtExpired(refresh, 10)) return usr;
    if (tok || usr || refresh) {
      localStorage.removeItem('buspay_merchant_token');
      localStorage.removeItem('buspay_merchant_refresh_token');
      localStorage.removeItem('buspay_merchant_user');
    }
    return null;
  });
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [authErr, setAuthErr] = useState<string | null>(null);

  const [tab, setTab] = useState<Tab>('overview');
  const [metrics, setMetrics] = useState<MerchantMetrics | null>(null);
  const [txs, setTxs] = useState<PaymentTx[]>([]);
  const [refunds, setRefunds] = useState<RefundItem[]>([]);
  const [webhooks, setWebhooks] = useState<WebhookLog[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedTx, setSelectedTx] = useState<PaymentTx | null>(null);
  const [decisionItem, setDecisionItem] = useState<{ item: RefundItem; decision: 'APPROVE' | 'REJECT' } | null>(null);
  const [decisionReason, setDecisionReason] = useState('');
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!user) return;
    setError(null);
    try {
      const qs = new URLSearchParams();
      if (statusFilter) qs.set('status', statusFilter);
      if (search.trim()) qs.set('search', search.trim());
      const [m, t, r, w] = await Promise.all([
        merchantFetch<MerchantMetrics>('/merchant/metrics'),
        merchantFetch<PaymentTx[]>(`/merchant/transactions?${qs.toString()}`),
        merchantFetch<RefundItem[]>('/merchant/refunds'),
        merchantFetch<WebhookLog[]>('/merchant/webhooks'),
      ]);
      setMetrics(m);
      setTxs(t);
      setRefunds(r);
      setWebhooks(w);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load merchant data.');
    }
  }, [user, statusFilter, search]);

  useEffect(() => {
    const unsubscribe = onMerchantAuthChanged(() => {
      setUser(getUser());
    });
    const tok = getToken();
    const refresh = getRefreshToken();
    if (isJwtExpired(tok) && refresh && !isJwtExpired(refresh, 10)) {
      void refreshMerchantToken();
    }
    return unsubscribe;
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthErr(null);
    try {
      const res = await merchantFetch<{
        access_token: string;
        refresh_token?: string;
        user: MerchantUser;
      }>('/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email, password }),
      });
      if (res.user.role !== 'merchant' && res.user.role !== 'admin') {
        setAuthErr('Merchant or admin account is required to access BusPay Console.');
        return;
      }
      saveAuth(res.access_token, res.user, res.refresh_token);
      setUser(res.user);
    } catch (err) {
      setAuthErr(err instanceof Error ? err.message : 'Login failed.');
    }
  };

  const submitDecision = async () => {
    if (!decisionItem || decisionReason.trim().length < 3) return;
    try {
      await merchantFetch(`/merchant/refunds/${decisionItem.item.refund_request_id}/decision`, {
        method: 'POST',
        body: JSON.stringify({
          decision: decisionItem.decision,
          reason: decisionReason.trim(),
        }),
      });
      setDecisionItem(null);
      setDecisionReason('');
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Decision failed.');
    }
  };

  if (!user) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-[#0D1C2E] px-4">
        <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
          <div className="mb-4 inline-flex items-center gap-1.5 rounded-full bg-[#FEF3C7] px-3 py-1 text-[11px] font-bold text-[#78350F]">
            <AlertTriangle className="h-3.5 w-3.5" /> TEST PAYMENT SIMULATOR CONSOLE
          </div>
          <h1 className="font-display text-2xl font-bold text-[#00355F]">BusPay Merchant Login</h1>
          <p className="mt-1 text-xs text-[#42474F]">Role-protected dashboard for simulated payments, refunds, and webhook logs.</p>
          <form onSubmit={handleLogin} className="mt-5 space-y-3 text-sm">
            <input
              required
              type="email"
              placeholder="Merchant email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl border border-[#C2C7D1] px-3 py-2"
            />
            <div className="relative">
              <input
                required
                type={showPassword ? 'text' : 'password'}
                placeholder="Password"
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
            {authErr && <p className="text-xs font-semibold text-[#BA1A1A]">{authErr}</p>}
            <button type="submit" className="w-full rounded-xl bg-[#00355F] py-2.5 font-bold text-white hover:bg-[#0F4C81]">
              Sign In to BusPay
            </button>
          </form>
        </div>
      </div>
    );
  }

  const navItems: Array<{ id: Tab; label: string; icon: typeof LayoutDashboard }> = [
    { id: 'overview', label: 'Overview', icon: LayoutDashboard },
    { id: 'transactions', label: 'Transactions', icon: CreditCard },
    { id: 'refunds', label: 'Refund Queue', icon: RotateCcw },
    { id: 'webhooks', label: 'Webhook Logs', icon: Webhook },
  ];

  const statusPill = (st: string) => {
    const map: Record<string, string> = {
      SUCCESS: 'bg-[#D1FAE5] text-[#064E3B]',
      REFUNDED: 'bg-[#D1FAE5] text-[#064E3B]',
      PARTIALLY_REFUNDED: 'bg-[#DBEAFE] text-[#1E3A8A]',
      ACCEPTED: 'bg-[#D1FAE5] text-[#064E3B]',
      PENDING: 'bg-[#FEF3C7] text-[#78350F]',
      PENDING_APPROVAL: 'bg-[#FEF3C7] text-[#78350F]',
      DUPLICATE_IGNORED: 'bg-[#EFF4FF] text-[#00355F]',
      FAILED: 'bg-[#FFDAD6] text-[#93000A]',
      DECLINED: 'bg-[#FFDAD6] text-[#93000A]',
      REJECTED: 'bg-[#FFDAD6] text-[#93000A]',
    };
    return `inline-flex rounded-full px-2.5 py-0.5 font-mono text-[11px] font-bold ${map[st] ?? 'bg-[#E2E8F0] text-[#334155]'}`;
  };

  return (
    <div className="flex min-h-screen bg-[#F8F9FF]">
      {/* Distinct dark operational sidebar from Stitch DESIGN.md */}
      <aside className="hidden w-64 shrink-0 flex-col bg-[#0D1C2E] text-[#EAF1FF] md:flex">
        <div className="border-b border-white/10 px-5 py-5">
          <div className="font-display text-xl font-bold tracking-tight text-white">BusPay</div>
          <div className="text-[11px] font-medium text-[#9EACC3]">Merchant Operations Console</div>
        </div>
        <nav className="flex-1 space-y-1 p-3">
          {navItems.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setTab(id)}
              className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm font-medium transition ${
                tab === id ? 'bg-[#1D2B3D] text-white' : 'text-[#9EACC3] hover:bg-white/5 hover:text-white'
              }`}
            >
              <Icon className="h-4 w-4" /> {label}
              {id === 'refunds' && metrics && metrics.pending_refund_approvals > 0 && (
                <span className="ml-auto rounded-full bg-[#B45309] px-2 py-0.5 text-[10px] font-bold text-white">
                  {metrics.pending_refund_approvals}
                </span>
              )}
            </button>
          ))}
        </nav>
        <div className="border-t border-white/10 p-4 text-xs">
          <div className="font-semibold text-white">{user.full_name}</div>
          <div className="text-[#9EACC3]">{user.email}</div>
          <button
            type="button"
            onClick={() => {
              clearAuth();
              setUser(null);
            }}
            className="mt-3 inline-flex items-center gap-1.5 rounded-lg bg-white/10 px-3 py-1.5 font-semibold text-white hover:bg-white/20"
          >
            <LogOut className="h-3.5 w-3.5" /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-[#C2C7D1]/70 bg-white px-6 py-4">
          <div className="flex items-center gap-3">
            <h1 className="font-display text-xl font-bold capitalize text-[#00355F]">{tab}</h1>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FEF3C7] px-3 py-1 text-[11px] font-bold text-[#78350F]">
              <ShieldAlert className="h-3.5 w-3.5" /> TEST SIMULATOR MODE — NO REAL MONEY
            </span>
          </div>
          <button
            type="button"
            onClick={loadAll}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#C2C7D1] px-3 py-1.5 text-xs font-semibold hover:bg-[#EFF4FF]"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh
          </button>
        </header>

        <main className="space-y-6 p-6">
          {error && <div className="rounded-xl bg-[#FFDAD6] p-3 text-sm text-[#93000A]">{error}</div>}

          {/* 8 KPI Metric Cards */}
          {metrics && (tab === 'overview' || tab === 'transactions') && (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              {[
                { label: 'Total Simulated Transactions', val: metrics.total_transactions, icon: Activity },
                { label: 'Successful', val: metrics.successful_transactions, icon: CheckCircle2 },
                { label: 'Failed / Declined / Expired', val: metrics.failed_transactions, icon: XCircle },
                { label: 'Pending', val: metrics.pending_transactions, icon: RefreshCw },
                { label: 'Refunded Transactions', val: metrics.refunded_transactions, icon: RotateCcw },
                { label: 'Pending Approvals', val: metrics.pending_refund_approvals, icon: AlertTriangle },
                { label: 'Gross Simulated (INR)', val: formatINR(metrics.gross_simulated_amount), icon: CreditCard },
                { label: 'Net / Refunded (INR)', val: `${formatINR(metrics.net_simulated_amount)} / ${formatINR(metrics.refunded_amount)}`, icon: CreditCard },
              ].map(({ label, val, icon: Icon }) => (
                <div key={label} className="rounded-xl border border-[#C2C7D1]/80 bg-white p-4 shadow-sm">
                  <div className="flex items-center justify-between text-xs font-semibold text-[#42474F]">
                    <span>{label}</span>
                    <Icon className="h-4 w-4 text-[#00355F]" />
                  </div>
                  <div className="mt-2 font-display text-2xl font-bold tabular-nums text-[#0D1C2E]">{val}</div>
                </div>
              ))}
            </div>
          )}

          {/* Transactions Table */}
          {(tab === 'overview' || tab === 'transactions') && (
            <section className="rounded-xl border border-[#C2C7D1] bg-white p-5 shadow-sm">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                <h2 className="font-display text-base font-bold text-[#00355F]">Simulated Payment Transactions</h2>
                <div className="flex flex-wrap items-center gap-2">
                  <div className="relative">
                    <Search className="absolute left-2.5 top-2 h-4 w-4 text-[#64748B]" />
                    <input
                      placeholder="Search Payment, Booking or Ticket ID"
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                      className="rounded-lg border border-[#C2C7D1] py-1.5 pl-8 pr-3 text-xs"
                    />
                  </div>
                  <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="rounded-lg border border-[#C2C7D1] px-2.5 py-1.5 text-xs"
                  >
                    <option value="">All statuses</option>
                    <option value="SUCCESS">SUCCESS</option>
                    <option value="PENDING">PENDING</option>
                    <option value="FAILED">FAILED</option>
                    <option value="PARTIALLY_REFUNDED">PARTIALLY_REFUNDED</option>
                    <option value="REFUNDED">REFUNDED</option>
                  </select>
                </div>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E2E8F0] text-[#42474F]">
                    <tr>
                      <th className="py-2 pr-3">Payment Ref</th>
                      <th className="py-2 pr-3">Booking ID</th>
                      <th className="py-2 pr-3">Method</th>
                      <th className="py-2 pr-3">Amount</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2 pr-3">Updated</th>
                      <th className="py-2">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F1F5F9]">
                    {txs.map((tx) => (
                      <tr key={tx.payment_transaction_id} className="hover:bg-[#F8F9FF]">
                        <td className="py-2.5 pr-3 font-mono font-semibold text-[#00355F]">{tx.payment_reference}</td>
                        <td className="py-2.5 pr-3 font-mono">{tx.booking_reference}</td>
                        <td className="py-2.5 pr-3">{tx.payment_method ?? '—'}</td>
                        <td className="py-2.5 pr-3 font-semibold tabular-nums">{formatINR(tx.amount)}</td>
                        <td className="py-2.5 pr-3"><span className={statusPill(tx.payment_status)}>{tx.payment_status}</span></td>
                        <td className="py-2.5 pr-3 text-[#64748B]">{formatIST(tx.updated_at)}</td>
                        <td className="py-2.5">
                          <button type="button" onClick={() => setSelectedTx(tx)} className="font-semibold text-[#00355F] hover:underline">
                            Inspect ({tx.attempts.length})
                          </button>
                        </td>
                      </tr>
                    ))}
                    {txs.length === 0 && (
                      <tr><td colSpan={7} className="py-6 text-center text-[#64748B]">No simulated transactions found.</td></tr>
                    )}
                  </tbody>
                </table>
              </div>
            </section>
          )}

          {/* Refund Request Queue */}
          {(tab === 'overview' || tab === 'refunds') && (
            <section className="rounded-xl border border-[#C2C7D1] bg-white p-5 shadow-sm">
              <h2 className="mb-3 font-display text-base font-bold text-[#00355F]">Refund Request Queue (Role-Protected)</h2>
              <div className="space-y-3">
                {refunds.map((rr) => (
                  <div key={rr.refund_request_id} className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-[#E2E8F0] bg-[#F8F9FF] p-4">
                    <div className="space-y-1 text-xs">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono font-bold text-[#00355F]">{rr.refund_reference}</span>
                        <span className={statusPill(rr.refund_status)}>{rr.refund_status}</span>
                        <span className="font-mono text-[#42474F]">{rr.booking_reference} / {rr.ticket_id ?? 'FULL'}</span>
                      </div>
                      <p className="font-medium text-[#0D1C2E]">
                        {rr.passenger_name ?? 'Passenger'} — Eligible: <strong className="text-[#006C53]">{formatINR(rr.eligible_amount)}</strong> ({rr.refund_percent_applied}%)
                      </p>
                      <p className="text-[#42474F]">{rr.policy_explanation}</p>
                      <p className="text-[#64748B]">Passenger reason: {rr.reason}</p>
                      {rr.merchant_decision_reason && (
                        <p className="font-semibold text-[#00355F]">Merchant note: {rr.merchant_decision_reason}</p>
                      )}
                    </div>
                    {rr.refund_status === 'PENDING_APPROVAL' && (
                      <div className="flex gap-2">
                        <button
                          type="button"
                          onClick={() => setDecisionItem({ item: rr, decision: 'APPROVE' })}
                          className="rounded-lg bg-[#006C53] px-3.5 py-2 text-xs font-bold text-white hover:bg-[#055744]"
                        >
                          Approve Refund
                        </button>
                        <button
                          type="button"
                          onClick={() => setDecisionItem({ item: rr, decision: 'REJECT' })}
                          className="rounded-lg border border-[#BA1A1A] px-3.5 py-2 text-xs font-bold text-[#BA1A1A] hover:bg-[#FFDAD6]"
                        >
                          Reject Refund
                        </button>
                      </div>
                    )}
                  </div>
                ))}
                {refunds.length === 0 && <p className="py-4 text-center text-xs text-[#64748B]">No refund requests in queue.</p>}
              </div>
            </section>
          )}

          {/* Webhook Delivery Logs */}
          {(tab === 'overview' || tab === 'webhooks') && (
            <section className="rounded-xl border border-[#C2C7D1] bg-white p-5 shadow-sm">
              <h2 className="mb-3 font-display text-base font-bold text-[#00355F]">Webhook Delivery &amp; Idempotency Logs</h2>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-[#E2E8F0] text-[#42474F]">
                    <tr>
                      <th className="py-2 pr-3">Event Type</th>
                      <th className="py-2 pr-3">Idempotency Key</th>
                      <th className="py-2 pr-3">HMAC Valid</th>
                      <th className="py-2 pr-3">Status</th>
                      <th className="py-2">Received</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#F1F5F9]">
                    {webhooks.map((w) => (
                      <tr key={w.webhook_log_id}>
                        <td className="py-2 pr-3 font-mono">{w.event_type}</td>
                        <td className="py-2 pr-3 font-mono text-[#42474F]">{w.idempotency_key}</td>
                        <td className="py-2 pr-3">{w.signature_valid ? 'YES' : 'NO'}</td>
                        <td className="py-2 pr-3"><span className={statusPill(w.processing_status)}>{w.processing_status}</span></td>
                        <td className="py-2 text-[#64748B]">{formatIST(w.received_at)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </section>
          )}
        </main>
      </div>

      {/* Transaction Attempt Detail Drawer */}
      {selectedTx && (
        <div className="fixed inset-0 z-50 flex justify-end bg-[#0D1C2E]/40">
          <div className="flex h-full w-full max-w-md flex-col bg-white p-6 shadow-2xl overflow-y-auto">
            <h3 className="font-display text-lg font-bold text-[#00355F]">{selectedTx.payment_reference}</h3>
            <p className="text-xs text-[#42474F]">Booking ID: <span className="font-mono">{selectedTx.booking_reference}</span> • {formatINR(selectedTx.amount)}</p>
            <div className="mt-4 space-y-2">
              <p className="text-xs font-bold uppercase text-[#42474F]">Payment Attempts</p>
              {selectedTx.attempts.map((a) => (
                <div key={a.payment_attempt_id} className="rounded-lg border border-[#E2E8F0] p-3 text-xs space-y-1">
                  <div className="flex justify-between font-bold">
                    <span>Attempt #{a.attempt_number} ({a.payment_method})</span>
                    <span className={statusPill(a.attempt_status)}>{a.attempt_status}</span>
                  </div>
                  <p className="font-mono text-[#42474F]">Ref: {a.test_instrument_ref ?? '—'}</p>
                  <p className="text-[#64748B]">{a.gateway_message}</p>
                </div>
              ))}
            </div>
            <button type="button" onClick={() => setSelectedTx(null)} className="mt-6 rounded-xl bg-[#00355F] py-2 text-xs font-bold text-white">
              Close Inspector
            </button>
          </div>
        </div>
      )}

      {/* Merchant Refund Decision Modal */}
      {decisionItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0D1C2E]/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
            <h3 className="font-display text-lg font-bold text-[#00355F]">
              Confirm {decisionItem.decision} — {decisionItem.item.refund_reference}
            </h3>
            <p className="mt-1 text-xs text-[#42474F]">
              Amount: <strong>{formatINR(decisionItem.item.eligible_amount)}</strong>. Enter an audit reason for this decision.
            </p>
            <textarea
              rows={3}
              value={decisionReason}
              onChange={(e) => setDecisionReason(e.target.value)}
              placeholder="Required audit reason..."
              className="mt-3 w-full rounded-xl border border-[#C2C7D1] p-2.5 text-sm"
            />
            <div className="mt-4 flex justify-end gap-2">
              <button type="button" onClick={() => setDecisionItem(null)} className="rounded-lg border border-[#C2C7D1] px-4 py-2 text-xs font-semibold">
                Cancel
              </button>
              <button
                type="button"
                disabled={decisionReason.trim().length < 3}
                onClick={submitDecision}
                className={`rounded-lg px-4 py-2 text-xs font-bold text-white disabled:opacity-40 ${
                  decisionItem.decision === 'APPROVE' ? 'bg-[#006C53]' : 'bg-[#BA1A1A]'
                }`}
              >
                Confirm {decisionItem.decision}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
