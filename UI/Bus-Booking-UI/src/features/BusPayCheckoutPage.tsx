import { AlertTriangle, CreditCard, Smartphone, Wallet } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { apiRequest } from '../services/api';
import type { BookingDetail, PaymentOut } from '../types';
import { formatINR } from '../utils/format';

export function BusPayCheckoutPage() {
  const { bookingId = '' } = useParams();
  const navigate = useNavigate();

  const [booking, setBooking] = useState<BookingDetail | null>(null);
  const [payment, setPayment] = useState<PaymentOut | null>(null);
  const [method, setMethod] = useState<'UPI_TEST' | 'WALLET_TEST' | 'CARD_TOKEN_TEST'>('UPI_TEST');
  const [instrumentRef, setInstrumentRef] = useState('test@buspay');
  const [scenario, setScenario] = useState<'SUCCESS' | 'FAILED' | 'PENDING' | 'DECLINED' | 'EXPIRED'>('SUCCESS');
  const [busy, setBusy] = useState(false);
  const [resultMsg, setResultMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const bk = await apiRequest<BookingDetail>(`/bookings/${bookingId}`);
        setBooking(bk);
        if (bk.booking_status === 'PENDING_PAYMENT') {
          const pay = await apiRequest<PaymentOut>('/payments/create', {
            method: 'POST',
            body: JSON.stringify({ booking_id: bk.booking_id }),
          });
          setPayment(pay);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Unable to start BusPay simulator session.');
      }
    })();
  }, [bookingId]);

  const changeMethod = (m: 'UPI_TEST' | 'WALLET_TEST' | 'CARD_TOKEN_TEST') => {
    setMethod(m);
    if (m === 'UPI_TEST') setInstrumentRef('test@buspay');
    else if (m === 'WALLET_TEST') setInstrumentRef('wallet_buspay_demo_01');
    else setInstrumentRef('tok_test_buspay_01');
  };

  const handleSimulate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!payment) return;
    setBusy(true);
    setError(null);
    setResultMsg(null);
    try {
      const updated = await apiRequest<PaymentOut>(`/payments/${payment.payment_transaction_id}/simulate`, {
        method: 'POST',
        body: JSON.stringify({
          payment_method: method,
          test_instrument_ref: instrumentRef,
          simulated_scenario: scenario,
        }),
      });
      setPayment(updated);
      if (updated.payment_status === 'SUCCESS') {
        navigate(`/bookings/${bookingId}`);
      } else {
        setResultMsg(
          `Simulator returned ${updated.payment_status}. Your booking is NOT confirmed (only backend-verified SUCCESS issues tickets).`
        );
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Simulation failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-[80vh]">
      {/* Persistent unmistakable TEST SIMULATOR banner */}
      <div className="border-b border-[#B45309]/40 bg-[#FEF3C7] px-4 py-3 text-center text-xs font-bold text-[#78350F] sm:text-sm">
        <span className="inline-flex items-center gap-2">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          TEST PAYMENT SIMULATOR — NO REAL MONEY. Do not enter real card numbers, CVV, PAN, or KYC details.
        </span>
      </div>

      <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6">
        {error && (
          <div className="mb-4 rounded-xl border border-[#BA1A1A]/30 bg-[#FFDAD6] p-4 text-sm text-[#93000A]">{error}</div>
        )}
        {resultMsg && (
          <div className="mb-4 rounded-xl border border-[#B45309]/40 bg-[#FEF3C7] p-4 text-sm font-medium text-[#78350F]">
            {resultMsg}
          </div>
        )}

        {booking && (
          <div className="rounded-2xl border border-[#C2C7D1] bg-white p-6 shadow-md">
            <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#E2E8F0] pb-4">
              <div>
                <p className="text-xs font-bold uppercase tracking-wide text-[#00355F]">BusPay Hosted Test Checkout</p>
                <h1 className="mt-1 font-display text-2xl font-bold text-[#0D1C2E]">
                  Booking ID: <span className="font-mono">{booking.booking_reference}</span>
                </h1>
                <p className="mt-1 text-sm text-[#42474F]">
                  {booking.route_label} • {booking.passenger_count} passenger(s) • {booking.operator_name}
                </p>
              </div>
              <div className="text-right">
                <span className="text-xs font-semibold uppercase text-[#42474F]">Amount Due</span>
                <div className="font-display text-3xl font-bold tabular-nums text-[#00355F]">
                  {formatINR(booking.net_amount)}
                </div>
              </div>
            </div>

            <form onSubmit={handleSimulate} className="mt-6 space-y-6">
              <div>
                <p className="mb-2 text-xs font-bold uppercase tracking-wide text-[#42474F]">
                  Synthetic Payment Method (No Real Financial Data)
                </p>
                <div className="grid gap-3 sm:grid-cols-3">
                  {[
                    { id: 'UPI_TEST' as const, label: 'Fictional UPI Handle', icon: Smartphone },
                    { id: 'WALLET_TEST' as const, label: 'Test Wallet', icon: Wallet },
                    { id: 'CARD_TOKEN_TEST' as const, label: 'Synthetic Card Token', icon: CreditCard },
                  ].map(({ id, label, icon: Icon }) => (
                    <button
                      key={id}
                      type="button"
                      onClick={() => changeMethod(id)}
                      className={`flex items-center gap-2 rounded-xl border-2 px-3 py-3 text-left text-xs font-semibold transition ${
                        method === id
                          ? 'border-[#00355F] bg-[#EFF4FF] text-[#00355F]'
                          : 'border-[#E2E8F0] bg-white text-[#42474F] hover:border-[#C2C7D1]'
                      }`}
                    >
                      <Icon className="h-4 w-4 shrink-0" /> {label}
                    </button>
                  ))}
                </div>
                <div className="mt-3">
                  <label className="mb-1 block text-xs font-semibold text-[#42474F]">
                    Synthetic Reference (read-only token for card simulation)
                  </label>
                  <input
                    value={instrumentRef}
                    readOnly={method === 'CARD_TOKEN_TEST'}
                    onChange={(e) => setInstrumentRef(e.target.value)}
                    className="w-full rounded-xl border border-[#C2C7D1] bg-[#F8F9FF] px-3 py-2 font-mono text-sm"
                  />
                </div>
              </div>

              <div>
                <p className="mb-2 text-xs font-bold uppercase tracking-wide text-[#42474F]">
                  Deterministic Test Outcome
                </p>
                <div className="flex flex-wrap gap-2">
                  {(['SUCCESS', 'FAILED', 'PENDING', 'DECLINED', 'EXPIRED'] as const).map((sc) => (
                    <button
                      key={sc}
                      type="button"
                      onClick={() => setScenario(sc)}
                      className={`rounded-full px-4 py-1.5 font-mono text-xs font-bold transition ${
                        scenario === sc
                          ? sc === 'SUCCESS'
                            ? 'bg-[#006C53] text-white'
                            : sc === 'PENDING'
                              ? 'bg-[#B45309] text-white'
                              : 'bg-[#BA1A1A] text-white'
                          : 'border border-[#C2C7D1] bg-white text-[#42474F]'
                      }`}
                    >
                      {sc}
                    </button>
                  ))}
                </div>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#E2E8F0] pt-4">
                <Link to={`/bookings/${bookingId}`} className="text-sm font-semibold text-[#42474F] hover:text-[#00355F]">
                  ← Back to Booking
                </Link>
                <button
                  type="submit"
                  disabled={busy || !payment}
                  className="rounded-xl bg-[#00355F] px-6 py-3 text-sm font-bold text-white hover:bg-[#0F4C81] disabled:opacity-50"
                >
                  {busy ? 'Simulating…' : `Simulate Payment (${scenario})`}
                </button>
              </div>
            </form>
          </div>
        )}
      </div>
    </div>
  );
}
