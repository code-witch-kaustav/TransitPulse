import { Clock3, RefreshCw, Users } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { SeatMap } from '../components/SeatMap';
import { apiRequest } from '../services/api';
import { useAuth } from '../store/AuthContext';
import type { BookingDetail, SeatHold, SeatItem, TripSeatMap, TripSummary } from '../types';
import { formatDuration, formatINR, formatISTDateTime, humanBusType } from '../utils/format';

interface PassengerFormRow {
  trip_seat_id: string;
  seat_label: string;
  fare_amount: string;
  passenger_name: string;
  passenger_age: number;
  passenger_gender: string;
  contact_phone: string;
}

interface HoldDraft {
  passengers: PassengerFormRow[];
  boardingName: string;
  droppingName: string;
  contactEmail: string;
  contactPhone: string;
}

const draftKey = (holdId: string) => `yatrabus_hold_draft_${holdId}`;

function loadDraft(holdId: string): HoldDraft | null {
  try {
    const raw = sessionStorage.getItem(draftKey(holdId));
    return raw ? (JSON.parse(raw) as HoldDraft) : null;
  } catch {
    return null;
  }
}

function clearDraft(holdId: string): void {
  sessionStorage.removeItem(draftKey(holdId));
}

function formatCountdown(msLeft: number): string {
  const totalSec = Math.max(0, Math.floor(msLeft / 1000));
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

export function TripBookingPage() {
  const { tripId = '' } = useParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [trip, setTrip] = useState<TripSummary | null>(null);
  const [seatMap, setSeatMap] = useState<TripSeatMap | null>(null);
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [hold, setHold] = useState<SeatHold | null>(null);
  const [holdRemainingMs, setHoldRemainingMs] = useState<number>(0);
  const [passengers, setPassengers] = useState<PassengerFormRow[]>([]);
  const [boardingName, setBoardingName] = useState('');
  const [droppingName, setDroppingName] = useState('');
  const [contactEmail, setContactEmail] = useState(user?.email ?? '');
  const [contactPhone, setContactPhone] = useState(user?.phone ?? '');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [t, sm] = await Promise.all([
        apiRequest<TripSummary>(`/trips/${tripId}`),
        apiRequest<TripSeatMap>(`/trips/${tripId}/seats?group_size=3`),
      ]);
      setTrip(t);
      setSeatMap(sm);
      setBoardingName((prev) => prev || t.boarding_points?.[0]?.name || t.source_city_name);
      setDroppingName((prev) => prev || t.dropping_points?.[0]?.name || t.destination_city_name);
      return sm;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load trip details.');
      return null;
    }
  }, [tripId]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const sm = await loadData();
      if (cancelled || !sm || !user) return;
      try {
        const active = await apiRequest<SeatHold | null>(
          `/seat-holds/active?trip_id=${encodeURIComponent(tripId)}`
        );
        if (cancelled || !active) return;

        const seatsById = new Map(
          [...sm.lower_deck, ...sm.upper_deck].map((s) => [s.trip_seat_id, s])
        );
        const draft = loadDraft(active.hold_id);
        setHold(active);
        setSelectedIds(active.seat_ids);
        setHoldRemainingMs(Math.max(0, new Date(active.expires_at).getTime() - Date.now()));

        if (draft) {
          setPassengers(draft.passengers);
          if (draft.boardingName) setBoardingName(draft.boardingName);
          if (draft.droppingName) setDroppingName(draft.droppingName);
          if (draft.contactEmail) setContactEmail(draft.contactEmail);
          setContactPhone(draft.contactPhone ?? '');
        } else {
          setPassengers(
            active.seat_ids.map((id, i) => {
              const s = seatsById.get(id);
              return {
                trip_seat_id: id,
                seat_label: s?.seat_label ?? active.seat_labels[i] ?? id,
                fare_amount: s?.fare_amount ?? '0',
                passenger_name: '',
                passenger_age: 28,
                passenger_gender: 'M',
                contact_phone: '',
              };
            })
          );
        }
      } catch {
        // Non-fatal: user can still view the seat map normally
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadData, tripId, user]);

  // Persist non-sensitive form draft while holding seats so accidental refresh restores edits.
  useEffect(() => {
    if (!hold || passengers.length === 0) return;
    const draft: HoldDraft = {
      passengers,
      boardingName,
      droppingName,
      contactEmail,
      contactPhone,
    };
    sessionStorage.setItem(draftKey(hold.hold_id), JSON.stringify(draft));
  }, [hold, passengers, boardingName, droppingName, contactEmail, contactPhone]);

  // Live countdown timer for active hold; auto-clears and refreshes when expired.
  useEffect(() => {
    if (!hold) {
      setHoldRemainingMs(0);
      return;
    }
    const tick = () => {
      const left = new Date(hold.expires_at).getTime() - Date.now();
      if (left <= 0) {
        clearDraft(hold.hold_id);
        setHold(null);
        setPassengers([]);
        setSelectedIds([]);
        setHoldRemainingMs(0);
        setError('Your 10-minute seat hold expired. Please select seats again.');
        void loadData();
        return false;
      }
      setHoldRemainingMs(left);
      return true;
    };
    if (!tick()) return;
    const timer = window.setInterval(() => {
      if (!tick()) window.clearInterval(timer);
    }, 1000);
    return () => window.clearInterval(timer);
  }, [hold, loadData]);

  const allSeats = seatMap ? [...seatMap.lower_deck, ...seatMap.upper_deck] : [];
  const selectedSeats = allSeats.filter((s) => selectedIds.includes(s.trip_seat_id));
  const selectedTotal = selectedSeats.reduce((acc, s) => acc + Number(s.fare_amount), 0);

  const toggleSeat = (seat: SeatItem) => {
    if (hold) return; // Lock selection once held
    setSelectedIds((prev) =>
      prev.includes(seat.trip_seat_id)
        ? prev.filter((id) => id !== seat.trip_seat_id)
        : prev.length >= 6
          ? prev
          : [...prev, seat.trip_seat_id]
    );
  };

  const selectSuggestion = (labels: string[]) => {
    if (hold) return;
    const ids = allSeats
      .filter((s) => labels.includes(s.seat_label) && s.seat_status === 'AVAILABLE')
      .map((s) => s.trip_seat_id);
    setSelectedIds(ids);
  };

  const handleHoldSeats = async () => {
    if (!user) {
      navigate(`/auth?next=/trips/${tripId}`);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const res = await apiRequest<SeatHold>('/seat-holds', {
        method: 'POST',
        body: JSON.stringify({ trip_id: tripId, seat_ids: selectedIds }),
      });
      setHold(res);
      setHoldRemainingMs(Math.max(0, new Date(res.expires_at).getTime() - Date.now()));
      setPassengers(
        selectedSeats.map((s) => ({
          trip_seat_id: s.trip_seat_id,
          seat_label: s.seat_label,
          fare_amount: s.fare_amount,
          passenger_name: '',
          passenger_age: 28,
          passenger_gender: 'M',
          contact_phone: '',
        }))
      );
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Seat hold failed.');
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const handleReleaseHold = async () => {
    if (!hold) return;
    setBusy(true);
    try {
      await apiRequest(`/seat-holds/${hold.hold_id}`, { method: 'DELETE' });
      clearDraft(hold.hold_id);
      setHold(null);
      setPassengers([]);
      setSelectedIds([]);
      await loadData();
    } finally {
      setBusy(false);
    }
  };

  const handleCreateBooking = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!hold) return;
    setBusy(true);
    setError(null);
    try {
      const bk = await apiRequest<BookingDetail>('/bookings', {
        method: 'POST',
        body: JSON.stringify({
          trip_id: tripId,
          hold_id: hold.hold_id,
          boarding_point_name: boardingName,
          dropping_point_name: droppingName,
          contact_email: contactEmail,
          contact_phone: contactPhone,
          passengers: passengers.map((p) => ({
            trip_seat_id: p.trip_seat_id,
            passenger_name: p.passenger_name,
            passenger_age: Number(p.passenger_age),
            passenger_gender: p.passenger_gender,
            contact_phone: p.contact_phone || undefined,
          })),
        }),
      });
      clearDraft(hold.hold_id);
      navigate(`/checkout/${bk.booking_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not create booking.');
    } finally {
      setBusy(false);
    }
  };

  if (!trip || !seatMap) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-12 text-center text-sm text-[#42474F]">
        {error ? <p className="text-[#BA1A1A]">{error}</p> : 'Loading live seat layout…'}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      {/* Header Summary */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#C2C7D1] bg-white p-5 shadow-sm">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-[#006C53]">
            {trip.operator_name} • {humanBusType(trip.bus_type)}
          </p>
          <h1 className="mt-0.5 font-display text-xl font-bold text-[#00355F]">
            {trip.source_city_name} → {trip.destination_city_name}
          </h1>
          <p className="mt-1 text-xs text-[#42474F]">
            {formatISTDateTime(trip.departure_time)} • Duration {formatDuration(trip.duration_minutes)} • {trip.bus_name}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={loadData}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#C2C7D1] px-3 py-1.5 text-xs font-semibold text-[#42474F] hover:bg-[#EFF4FF]"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Refresh Availability
          </button>
          <Link to="/search" className="text-xs font-semibold text-[#00355F] hover:underline">
            ← Back to results
          </Link>
        </div>
      </div>

      {error && (
        <div className="mb-4 rounded-xl border border-[#BA1A1A]/30 bg-[#FFDAD6] px-4 py-3 text-sm font-medium text-[#93000A]">
          {error}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1fr_360px]">
        {/* Interactive Seat Map */}
        <SeatMap
          lowerDeck={seatMap.lower_deck}
          upperDeck={seatMap.upper_deck}
          hasUpperDeck={seatMap.has_upper_deck}
          selectedSeatIds={selectedIds}
          adjacentSuggestions={seatMap.adjacent_suggestions}
          onToggleSeat={toggleSeat}
          onSelectSuggestion={selectSuggestion}
        />

        {/* Selection / Hold / Family Details Sidebar */}
        <aside className="h-fit space-y-4 rounded-xl border border-[#C2C7D1] bg-white p-5 shadow-sm">
          <h2 className="flex items-center gap-2 font-display text-base font-bold text-[#00355F]">
            <Users className="h-4 w-4" /> Your Selection ({selectedSeats.length})
          </h2>

          {!hold ? (
            <>
              {selectedSeats.length === 0 ? (
                <p className="text-sm text-[#42474F]">
                  Click one or more available seats on the map to start a family/group booking (up to 6 seats).
                </p>
              ) : (
                <div className="space-y-2">
                  {selectedSeats.map((s) => (
                    <div key={s.trip_seat_id} className="flex items-center justify-between rounded-lg bg-[#EFF4FF] px-3 py-2 text-sm">
                      <span className="font-mono font-semibold text-[#00355F]">
                        {s.seat_label} <span className="text-[11px] font-normal text-[#42474F]">({s.deck})</span>
                      </span>
                      <span className="font-semibold tabular-nums">{formatINR(s.fare_amount)}</span>
                    </div>
                  ))}
                  <div className="flex items-center justify-between border-t border-[#E2E8F0] pt-3">
                    <span className="text-sm font-semibold">Total Fare</span>
                    <span className="font-display text-xl font-bold tabular-nums text-[#00355F]">
                      {formatINR(selectedTotal)}
                    </span>
                  </div>
                  <button
                    type="button"
                    disabled={busy}
                    onClick={handleHoldSeats}
                    className="mt-2 w-full rounded-xl bg-[#006C53] py-3 text-sm font-bold text-white hover:bg-[#055744] disabled:opacity-50"
                  >
                    {busy ? 'Locking seats…' : user ? 'Hold Seats & Enter Passengers' : 'Login to Hold Seats'}
                  </button>
                </div>
              )}
            </>
          ) : (
            <form onSubmit={handleCreateBooking} className="space-y-3">
              <div className="flex items-center justify-between gap-2 rounded-lg border border-[#B45309]/40 bg-[#FEF3C7] px-3 py-2 text-xs font-semibold text-[#78350F]">
                <span className="inline-flex items-center gap-1.5">
                  <Clock3 className="h-4 w-4 shrink-0" />
                  <span>
                    Seats held: {hold.seat_labels.join(', ')}
                    {holdRemainingMs > 0 && (
                      <span className="ml-1.5 font-mono tabular-nums text-[#92400E]">
                        ({formatCountdown(holdRemainingMs)})
                      </span>
                    )}
                  </span>
                </span>
                <button type="button" onClick={handleReleaseHold} className="shrink-0 underline">
                  Release
                </button>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                <div>
                  <label className="font-semibold text-[#42474F]">Boarding Point</label>
                  <select
                    value={boardingName}
                    onChange={(e) => setBoardingName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-[#C2C7D1] p-1.5"
                  >
                    {(trip.boarding_points.length > 0 ? trip.boarding_points : [{ name: trip.source_city_name, stop_id: '', time: '' }]).map((b) => (
                      <option key={b.name} value={b.name}>{b.name}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="font-semibold text-[#42474F]">Dropping Point</label>
                  <select
                    value={droppingName}
                    onChange={(e) => setDroppingName(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-[#C2C7D1] p-1.5"
                  >
                    {(trip.dropping_points.length > 0 ? trip.dropping_points : [{ name: trip.destination_city_name, stop_id: '', time: '' }]).map((d) => (
                      <option key={d.name} value={d.name}>{d.name}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 text-xs">
                <div>
                  <label className="font-semibold text-[#42474F]">Contact Email</label>
                  <input
                    required
                    type="email"
                    value={contactEmail}
                    onChange={(e) => setContactEmail(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-[#C2C7D1] p-1.5"
                  />
                </div>
                <div>
                  <label className="font-semibold text-[#42474F]">Contact Phone</label>
                  <input
                    value={contactPhone}
                    onChange={(e) => setContactPhone(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-[#C2C7D1] p-1.5"
                  />
                </div>
              </div>

              <div className="space-y-2.5 border-t border-[#E2E8F0] pt-3">
                <p className="text-xs font-bold uppercase tracking-wide text-[#00355F]">
                  Passenger Details (Each gets a unique Ticket ID)
                </p>
                {passengers.map((p, idx) => (
                  <div key={p.trip_seat_id} className="rounded-lg border border-[#E2E8F0] bg-[#F8F9FF] p-2.5 text-xs space-y-2">
                    <div className="flex justify-between font-semibold">
                      <span>Passenger {idx + 1} • Seat <span className="font-mono">{p.seat_label}</span></span>
                      <span className="tabular-nums">{formatINR(p.fare_amount)}</span>
                    </div>
                    <input
                      required
                      placeholder="Full Name"
                      value={p.passenger_name}
                      onChange={(e) =>
                        setPassengers((prev) => prev.map((row, i) => (i === idx ? { ...row, passenger_name: e.target.value } : row)))
                      }
                      className="w-full rounded-md border border-[#C2C7D1] bg-white px-2 py-1.5"
                    />
                    <div className="grid grid-cols-2 gap-2">
                      <input
                        required
                        type="number"
                        min={1}
                        max={120}
                        value={p.passenger_age}
                        onChange={(e) =>
                          setPassengers((prev) => prev.map((row, i) => (i === idx ? { ...row, passenger_age: Number(e.target.value) } : row)))
                        }
                        className="rounded-md border border-[#C2C7D1] bg-white px-2 py-1.5"
                        placeholder="Age"
                      />
                      <select
                        value={p.passenger_gender}
                        onChange={(e) =>
                          setPassengers((prev) => prev.map((row, i) => (i === idx ? { ...row, passenger_gender: e.target.value } : row)))
                        }
                        className="rounded-md border border-[#C2C7D1] bg-white px-2 py-1.5"
                      >
                        <option value="M">Male</option>
                        <option value="F">Female</option>
                        <option value="O">Other</option>
                      </select>
                    </div>
                  </div>
                ))}
              </div>

              <button
                type="submit"
                disabled={busy}
                className="w-full rounded-xl bg-[#00355F] py-3 text-sm font-bold text-white hover:bg-[#0F4C81] disabled:opacity-50"
              >
                {busy ? 'Creating booking…' : `Proceed to BusPay Checkout (${formatINR(hold.total_fare)})`}
              </button>
            </form>
          )}
        </aside>
      </div>
    </div>
  );
}
