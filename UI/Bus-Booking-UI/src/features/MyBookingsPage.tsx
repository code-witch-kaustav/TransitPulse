import { ArrowRight, FileDown } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiRequest, downloadAuthenticatedFile } from '../services/api';
import { useAuth } from '../store/AuthContext';
import type { BookingDetail } from '../types';
import { formatINR, formatISTDateTime } from '../utils/format';

export function MyBookingsPage() {
  const { user } = useAuth();
  const [bookings, setBookings] = useState<BookingDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) {
      setLoading(false);
      return;
    }
    apiRequest<BookingDetail[]>('/bookings')
      .then(setBookings)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [user]);

  if (!user) {
    return (
      <div className="mx-auto max-w-lg px-4 py-16 text-center">
        <h1 className="font-display text-2xl font-bold text-[#00355F]">My Bookings</h1>
        <p className="mt-2 text-sm text-[#42474F]">Sign in to view your Booking IDs, individual Ticket IDs, and download PDF/PNG tickets.</p>
        <Link to="/auth?next=/bookings" className="mt-4 inline-block rounded-xl bg-[#00355F] px-6 py-2.5 text-sm font-bold text-white">
          Login / Sign Up
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <h1 className="font-display text-2xl font-bold text-[#00355F]">My Bookings</h1>
      <p className="mt-1 text-sm text-[#42474F]">Family/group Booking IDs and passenger Ticket IDs linked to your account.</p>

      {error && <div className="mt-4 rounded-xl bg-[#FFDAD6] p-3 text-sm text-[#93000A]">{error}</div>}
      {loading ? (
        <div className="mt-6 h-32 animate-pulse rounded-xl bg-white" />
      ) : bookings.length === 0 ? (
        <div className="mt-6 rounded-xl border border-[#C2C7D1] bg-white p-10 text-center">
          <p className="font-semibold text-[#0D1C2E]">No bookings yet.</p>
          <Link to="/" className="mt-3 inline-block rounded-lg bg-[#006C53] px-4 py-2 text-xs font-bold text-white">
            Search Buses
          </Link>
        </div>
      ) : (
        <div className="mt-6 space-y-4">
          {bookings.map((b) => (
            <article key={b.booking_id} className="rounded-xl border border-[#C2C7D1] bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-sm font-bold text-[#00355F]">{b.booking_reference}</span>
                    <span className="rounded-full bg-[#EFF4FF] px-2.5 py-0.5 text-[11px] font-bold text-[#00355F]">
                      {b.booking_status}
                    </span>
                  </div>
                  <h2 className="mt-1 font-display text-lg font-bold">{b.route_label}</h2>
                  <p className="text-xs text-[#42474F]">
                    {b.operator_name} • {formatISTDateTime(b.departure_time)} • {b.passenger_count} passenger(s)
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="font-display text-xl font-bold tabular-nums text-[#00355F]">{formatINR(b.net_amount)}</span>
                  <button
                    type="button"
                    onClick={() => downloadAuthenticatedFile(`/bookings/${b.booking_id}/documents/pdf`, `${b.booking_reference}-tickets.pdf`)}
                    className="inline-flex items-center gap-1 rounded-lg border border-[#C2C7D1] px-3 py-2 text-xs font-semibold hover:bg-[#EFF4FF]"
                  >
                    <FileDown className="h-3.5 w-3.5" /> PDF
                  </button>
                  <Link
                    to={`/bookings/${b.booking_id}`}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#00355F] px-3 py-2 text-xs font-bold text-white hover:bg-[#0F4C81]"
                  >
                    Manage <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </div>
              <div className="mt-3 flex flex-wrap gap-2">
                {b.passengers.map((p) => (
                  <span key={p.ticket_id} className="rounded-md bg-[#F8F9FF] px-2.5 py-1 font-mono text-[11px] text-[#42474F]">
                    {p.ticket_id} ({p.seat_label} • {p.passenger_status})
                  </span>
                ))}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
}
