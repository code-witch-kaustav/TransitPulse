import {
  Archive,
  CheckCircle2,
  FileDown,
  History,
  ImageDown,
  QrCode,
  XCircle,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { apiRequest, downloadAuthenticatedFile } from '../services/api';
import { useAuth } from '../store/AuthContext';
import type { BookingDetail, BookingPassenger, RefundEligibility } from '../types';
import { formatINR, formatISTDateTime } from '../utils/format';

export function BookingDetailPage() {
  const { user } = useAuth();
  const { bookingId = '' } = useParams();
  const [booking, setBooking] = useState<BookingDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [cancelTarget, setCancelTarget] = useState<{ pax: BookingPassenger; elig: RefundEligibility } | null>(null);
  const [cancelReason, setCancelReason] = useState('Change of travel plans');
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    if (!user) return;
    try {
      const data = await apiRequest<BookingDetail>(`/bookings/${bookingId}`);
      setBooking(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load booking.');
    }
  }, [bookingId, user]);

  useEffect(() => {
    void load();
  }, [load]);

  if (!user) {
    return (
      <div className="mx-auto max-w-lg px-4 py-16 text-center">
        <h1 className="font-display text-2xl font-bold text-[#00355F]">Booking Details</h1>
        <p className="mt-2 text-sm text-[#42474F]">Your session expired or you are signed out. Sign in to view booking <span className="font-mono font-semibold">{bookingId}</span>.</p>
        <Link to={`/auth?next=/bookings/${encodeURIComponent(bookingId)}`} className="mt-4 inline-block rounded-xl bg-[#00355F] px-6 py-2.5 text-sm font-bold text-white">
          Login / Sign Up
        </Link>
      </div>
    );
  }

  const openCancelModal = async (pax: BookingPassenger) => {
    if (!booking) return;
    setError(null);
    try {
      const elig = await apiRequest<RefundEligibility>(
        `/cancellations/eligibility?booking_id=${booking.booking_id}&booking_passenger_id=${pax.booking_passenger_id}`
      );
      setCancelTarget({ pax, elig });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not check eligibility.');
    }
  };

  const confirmCancelPassenger = async () => {
    if (!booking || !cancelTarget) return;
    setBusy(true);
    setError(null);
    try {
      await apiRequest('/refunds/requests', {
        method: 'POST',
        body: JSON.stringify({
          booking_id: booking.booking_id,
          booking_passenger_id: cancelTarget.pax.booking_passenger_id,
          reason: cancelReason,
          confirm_cancellation: true,
        }),
      });
      setNotice(
        `Ticket ${cancelTarget.pax.ticket_id} cancelled. Refund request submitted for merchant review in BusPay UI.`
      );
      setCancelTarget(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Cancellation failed.');
    } finally {
      setBusy(false);
    }
  };

  if (!booking) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-12 text-center text-sm">
        {error ? <p className="text-[#BA1A1A]">{error}</p> : 'Loading booking details…'}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
      {error && (
        <div className="rounded-xl border border-[#BA1A1A]/30 bg-[#FFDAD6] px-4 py-3 text-sm text-[#93000A]">{error}</div>
      )}
      {notice && (
        <div className="rounded-xl border border-[#006C53]/30 bg-[#D1FAE5] px-4 py-3 text-sm font-medium text-[#064E3B]">{notice}</div>
      )}

      {/* Parent Booking Banner */}
      <section className="rounded-2xl border border-[#C2C7D1] bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              {booking.booking_status === 'CANCELLED' ? (
                <XCircle className="h-5 w-5 text-[#BA1A1A]" />
              ) : (
                <CheckCircle2 className="h-5 w-5 text-[#006C53]" />
              )}
              <span className="rounded-full bg-[#EFF4FF] px-3 py-0.5 text-xs font-bold text-[#00355F]">
                {booking.booking_status}
              </span>
              {booking.payment_status && (
                <span className="rounded-full bg-[#D1FAE5] px-2.5 py-0.5 text-xs font-semibold text-[#064E3B]">
                  Payment: {booking.payment_status}
                </span>
              )}
            </div>
            <h1 className="mt-2 font-display text-2xl font-bold text-[#0D1C2E]">
              Booking ID: <span className="font-mono text-[#00355F]">{booking.booking_reference}</span>
            </h1>
            <p className="mt-1 text-sm text-[#42474F]">
              {booking.route_label} • {booking.operator_name} ({booking.bus_name})
            </p>
            <p className="mt-0.5 text-xs text-[#64748B]">
              Departs {formatISTDateTime(booking.departure_time)} • Boarding: {booking.boarding_point_name ?? booking.source_city_name} → Dropping: {booking.dropping_point_name ?? booking.destination_city_name}
            </p>
          </div>

          <div className="text-right">
            <div className="text-xs font-semibold text-[#42474F]">Total Paid (INR)</div>
            <div className="font-display text-2xl font-bold tabular-nums text-[#00355F]">
              {formatINR(booking.net_amount)}
            </div>
            {Number(booking.refunded_amount) > 0 && (
              <div className="text-xs font-semibold text-[#006C53]">
                Refunded: {formatINR(booking.refunded_amount)}
              </div>
            )}
          </div>
        </div>

        {/* Download Actions (exact required product labels) */}
        <div className="mt-5 flex flex-wrap gap-3 border-t border-[#E2E8F0] pt-4">
          {booking.booking_status === 'PENDING_PAYMENT' && (
            <Link
              to={`/checkout/${booking.booking_id}`}
              className="rounded-xl bg-[#B45309] px-5 py-2.5 text-sm font-bold text-white hover:bg-[#92400E]"
            >
              Complete BusPay Test Checkout
            </Link>
          )}
          <button
            type="button"
            onClick={() =>
              downloadAuthenticatedFile(
                `/bookings/${booking.booking_id}/documents/pdf`,
                `${booking.booking_reference}-tickets.pdf`
              )
            }
            className="inline-flex items-center gap-2 rounded-xl bg-[#00355F] px-5 py-2.5 text-sm font-bold text-white hover:bg-[#0F4C81]"
          >
            <FileDown className="h-4 w-4" /> Download combined PDF
          </button>
          <button
            type="button"
            onClick={() =>
              downloadAuthenticatedFile(
                `/bookings/${booking.booking_id}/documents/ticket-cards.zip`,
                `${booking.booking_reference}-ticket-cards.zip`
              )
            }
            className="inline-flex items-center gap-2 rounded-xl border border-[#00355F] bg-white px-5 py-2.5 text-sm font-bold text-[#00355F] hover:bg-[#EFF4FF]"
          >
            <Archive className="h-4 w-4" /> Download all ticket images
          </button>
        </div>
      </section>

      {/* Individual Passenger Ticket Cards */}
      <section>
        <h2 className="mb-3 font-display text-lg font-bold text-[#00355F]">
          Passenger Tickets ({booking.passengers.length})
        </h2>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {booking.passengers.map((p) => {
            const isCancelled = p.passenger_status === 'CANCELLED';
            return (
              <article
                key={p.booking_passenger_id}
                className={`flex flex-col justify-between rounded-xl border p-4 shadow-sm ${
                  isCancelled ? 'border-[#BA1A1A]/40 bg-[#FEF2F2]' : 'border-[#C2C7D1] bg-white'
                }`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-bold text-[#00355F]">{p.ticket_id}</span>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                        isCancelled
                          ? 'bg-[#FFDAD6] text-[#93000A]'
                          : p.passenger_status === 'CONFIRMED'
                            ? 'bg-[#D1FAE5] text-[#064E3B]'
                            : 'bg-[#FEF3C7] text-[#78350F]'
                      }`}
                    >
                      {p.passenger_status}
                    </span>
                  </div>
                  <h3 className="mt-2 font-display text-base font-bold text-[#0D1C2E]">{p.passenger_name}</h3>
                  <p className="text-xs text-[#42474F]">
                    Age {p.passenger_age}{p.passenger_gender ? ` • ${p.passenger_gender}` : ''} • Seat{' '}
                    <strong className="font-mono">{p.seat_label}</strong> • {formatINR(p.fare_amount)}
                  </p>
                  <div className="mt-3 flex items-center gap-2 rounded-lg border border-dashed border-[#C2C7D1] bg-white/80 px-3 py-2 text-[11px] text-[#42474F]">
                    <QrCode className="h-5 w-5 text-[#00355F]" />
                    <span>Opaque validation QR embedded inside downloaded card/PDF (no PII).</span>
                  </div>
                </div>

                <div className="mt-4 flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    onClick={() =>
                      downloadAuthenticatedFile(
                        `/tickets/${p.ticket_id}/card.png`,
                        `${p.ticket_id}.png`
                      )
                    }
                    className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-[#EFF4FF] px-3 py-2 text-xs font-bold text-[#00355F] hover:bg-[#DCE9FF]"
                  >
                    <ImageDown className="h-3.5 w-3.5" /> Download ticket image
                  </button>
                  {p.passenger_status === 'CONFIRMED' && (
                    <button
                      type="button"
                      onClick={() => openCancelModal(p)}
                      className="rounded-lg border border-[#BA1A1A]/40 px-3 py-2 text-xs font-bold text-[#BA1A1A] hover:bg-[#FFDAD6]"
                    >
                      Cancel passenger
                    </button>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      </section>

      {/* Immutable Append-Only Event History */}
      {booking.event_history.length > 0 && (
        <section className="rounded-xl border border-[#C2C7D1] bg-white p-5">
          <h2 className="mb-3 flex items-center gap-2 font-display text-base font-bold text-[#00355F]">
            <History className="h-4 w-4" /> Append-Only Booking Event History
          </h2>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#E2E8F0] text-[#42474F]">
                <tr>
                  <th className="py-2 pr-3 font-mono">Seq</th>
                  <th className="py-2 pr-3">Transition</th>
                  <th className="py-2 pr-3">Event Type</th>
                  <th className="py-2 pr-3">Actor</th>
                  <th className="py-2 pr-3">Reason</th>
                  <th className="py-2">Timestamp (IST)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F1F5F9]">
                {booking.event_history.map((ev) => (
                  <tr key={ev.event_id}>
                    <td className="py-2 pr-3 font-mono font-semibold text-[#00355F]">#{ev.ingestion_seq}</td>
                    <td className="py-2 pr-3 font-mono">
                      {ev.previous_status ?? 'NULL'} → <strong>{ev.new_status}</strong>
                    </td>
                    <td className="py-2 pr-3">{ev.event_type}</td>
                    <td className="py-2 pr-3">{ev.actor_type}</td>
                    <td className="py-2 pr-3 text-[#42474F]">{ev.reason ?? '—'}</td>
                    <td className="py-2 tabular-nums text-[#64748B]">{formatISTDateTime(ev.event_timestamp)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Passenger Cancellation & Provisional Policy Confirmation Modal */}
      {cancelTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#0D1C2E]/50 p-4">
          <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-2xl">
            <h3 className="font-display text-lg font-bold text-[#00355F]">
              Cancel Passenger Ticket ({cancelTarget.pax.ticket_id})
            </h3>
            <p className="mt-1 text-sm text-[#42474F]">
              Cancelling <strong>{cancelTarget.pax.passenger_name}</strong> will NOT affect other passengers in{' '}
              <span className="font-mono">{booking.booking_reference}</span>.
            </p>
            <div className="mt-4 rounded-xl border border-[#C2C7D1] bg-[#F8F9FF] p-3 text-xs space-y-1">
              <p><strong>Backend Eligibility:</strong> {cancelTarget.elig.eligible ? 'ELIGIBLE' : 'INELIGIBLE'}</p>
              <p><strong>Refund Amount:</strong> <span className="font-bold text-[#006C53]">{formatINR(cancelTarget.elig.eligible_amount)}</span> ({cancelTarget.elig.refund_percent}%)</p>
              <p className="text-[#42474F]">{cancelTarget.elig.policy_explanation}</p>
            </div>
            {cancelTarget.elig.eligible && (
              <div className="mt-3">
                <label className="text-xs font-semibold text-[#42474F]">Reason for cancellation</label>
                <input
                  value={cancelReason}
                  onChange={(e) => setCancelReason(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-[#C2C7D1] p-2 text-sm"
                />
              </div>
            )}
            <div className="mt-5 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setCancelTarget(null)}
                className="rounded-lg border border-[#C2C7D1] px-4 py-2 text-xs font-semibold"
              >
                Keep Ticket
              </button>
              {cancelTarget.elig.eligible && (
                <button
                  type="button"
                  disabled={busy}
                  onClick={confirmCancelPassenger}
                  className="rounded-lg bg-[#BA1A1A] px-4 py-2 text-xs font-bold text-white hover:bg-[#93000A]"
                >
                  {busy ? 'Submitting…' : 'Confirm Cancellation & Request Refund'}
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
