import { ArrowRight, Clock, Filter, Star } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { JourneyDateInput } from '../components/JourneyDateInput';
import { apiRequest } from '../services/api';
import type { Operator, TripSummary } from '../types';
import { formatDateDDMMYYYY, formatDuration, formatINR, formatISTTime, humanBusType, todayISO } from '../utils/format';

interface SearchResp {
  source_city_id: string;
  destination_city_id: string;
  journey_date: string;
  total: number;
  trips: TripSummary[];
}

export function SearchResultsPage() {
  const [params, setParams] = useSearchParams();
  const from = params.get('from') ?? 'CTY-KOL';
  const to = params.get('to') ?? 'CTY-DIG';
  const date = params.get('date') ?? todayISO();

  const [trips, setTrips] = useState<TripSummary[]>([]);
  const [operators, setOperators] = useState<Operator[]>([]);
  const [busType, setBusType] = useState('');
  const [operatorId, setOperatorId] = useState('');
  const [depWindow, setDepWindow] = useState('');
  const [minSeats, setMinSeats] = useState(1);
  const [sortBy, setSortBy] = useState('departure');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<Operator[]>('/operators').then(setOperators).catch(() => undefined);
  }, []);

  useEffect(() => {
    setLoading(true);
    setError(null);
    const qs = new URLSearchParams({
      source_city_id: from,
      destination_city_id: to,
      journey_date: date,
      min_seats: String(minSeats),
      sort_by: sortBy,
    });
    if (busType) qs.set('bus_type', busType);
    if (operatorId) qs.set('operator_id', operatorId);
    if (depWindow) qs.set('departure_window', depWindow);

    apiRequest<SearchResp>(`/trips?${qs.toString()}`)
      .then((res) => setTrips(res.trips))
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [from, to, date, busType, operatorId, depWindow, minSeats, sortBy]);

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#C2C7D1] bg-white px-5 py-3 shadow-sm">
        <div>
          <h1 className="font-display text-lg font-bold text-[#00355F]">
            {trips[0]
              ? `${trips[0].source_city_name} → ${trips[0].destination_city_name}`
              : `${from} → ${to}`}
          </h1>
          <p className="text-xs text-[#42474F]">
            Journey date: <strong className="font-mono">{formatDateDDMMYYYY(date)}</strong> • {trips.length} bus(es) found
          </p>
        </div>
        <div className="flex items-center gap-2">
          <JourneyDateInput
            value={date}
            compact
            className="w-36"
            onChange={(iso) => {
              const next = new URLSearchParams(params);
              next.set('date', iso);
              setParams(next);
            }}
          />
          <Link to="/" className="rounded-lg border border-[#00355F] px-3 py-1.5 text-xs font-semibold text-[#00355F] hover:bg-[#EFF4FF]">
            Modify Search
          </Link>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
        {/* Filter Sidebar */}
        <aside className="h-fit rounded-xl border border-[#C2C7D1] bg-white p-4">
          <div className="mb-4 flex items-center gap-2 font-display text-sm font-bold text-[#00355F]">
            <Filter className="h-4 w-4" /> Filters
          </div>

          <div className="space-y-4 text-xs">
            <div>
              <label className="mb-1.5 block font-semibold text-[#42474F]">Departure Window</label>
              <select
                value={depWindow}
                onChange={(e) => setDepWindow(e.target.value)}
                className="w-full rounded-lg border border-[#C2C7D1] p-2"
              >
                <option value="">Any time</option>
                <option value="morning">Morning (05:00 – 12:00)</option>
                <option value="afternoon">Afternoon (12:00 – 17:00)</option>
                <option value="evening">Evening (17:00 – 21:00)</option>
                <option value="night">Night (21:00 – 05:00)</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block font-semibold text-[#42474F]">Bus Type</label>
              <select
                value={busType}
                onChange={(e) => setBusType(e.target.value)}
                className="w-full rounded-lg border border-[#C2C7D1] p-2"
              >
                <option value="">All types</option>
                <option value="AC_SEATER_2X2">AC Seater 2+2</option>
                <option value="AC_SEATER_2X1">AC Seater 2+1</option>
                <option value="AC_SLEEPER">AC Sleeper (Dual Deck)</option>
                <option value="AC_SEMI_SLEEPER">AC Semi-Sleeper</option>
                <option value="NON_AC_SEATER_2X2">Non-AC Seater 2+2</option>
              </select>
            </div>

            <div>
              <label className="mb-1.5 block font-semibold text-[#42474F]">Operator</label>
              <select
                value={operatorId}
                onChange={(e) => setOperatorId(e.target.value)}
                className="w-full rounded-lg border border-[#C2C7D1] p-2"
              >
                <option value="">All operators</option>
                {operators.map((op) => (
                  <option key={op.operator_id} value={op.operator_id}>{op.operator_name}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1.5 block font-semibold text-[#42474F]">Minimum Available Seats</label>
              <input
                type="number"
                min={1}
                max={10}
                value={minSeats}
                onChange={(e) => setMinSeats(Math.max(1, Number(e.target.value) || 1))}
                className="w-full rounded-lg border border-[#C2C7D1] p-2"
              />
            </div>

            <button
              type="button"
              onClick={() => {
                setBusType('');
                setOperatorId('');
                setDepWindow('');
                setMinSeats(1);
              }}
              className="w-full rounded-lg border border-[#C2C7D1] py-1.5 font-semibold text-[#42474F] hover:bg-[#F8F9FF]"
            >
              Reset Filters
            </button>
          </div>
        </aside>

        {/* Results */}
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="font-semibold text-[#42474F]">Sort by:</span>
            <div className="flex flex-wrap gap-1.5">
              {(['departure', 'arrival', 'fare', 'duration'] as const).map((s) => (
                <button
                  key={s}
                  type="button"
                  onClick={() => setSortBy(s)}
                  className={`rounded-full px-3 py-1 font-semibold capitalize ${
                    sortBy === s
                      ? 'bg-[#00355F] text-white'
                      : 'border border-[#C2C7D1] bg-white text-[#42474F] hover:bg-[#EFF4FF]'
                  }`}
                >
                  {s}
                </button>
              ))}
            </div>
          </div>

          {error && (
            <div className="rounded-xl border border-[#BA1A1A]/30 bg-[#FFDAD6] p-4 text-sm text-[#93000A]">
              {error}
            </div>
          )}

          {loading ? (
            <div className="space-y-3">
              {[1, 2, 3].map((k) => (
                <div key={k} className="h-32 animate-pulse rounded-xl bg-white" />
              ))}
            </div>
          ) : trips.length === 0 ? (
            <div className="rounded-xl border border-[#C2C7D1] bg-white p-10 text-center">
              <p className="font-display text-base font-bold text-[#00355F]">No matching buses found</p>
              <p className="mt-1 text-sm text-[#42474F]">Try adjusting your journey date or clearing filters.</p>
            </div>
          ) : (
            trips.map((t) => (
              <article
                key={t.trip_id}
                className="flex flex-col gap-4 rounded-xl border border-[#C2C7D1] bg-white p-5 shadow-sm transition hover:border-[#00355F] md:flex-row md:items-center md:justify-between"
              >
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="font-display text-base font-bold text-[#0D1C2E]">{t.operator_name}</h2>
                    <span className="inline-flex items-center gap-1 rounded-full bg-[#D1FAE5] px-2 py-0.5 text-[11px] font-bold text-[#064E3B]">
                      <Star className="h-3 w-3 fill-current" /> {t.operator_rating}
                    </span>
                    <span className="rounded-full bg-[#EFF4FF] px-2.5 py-0.5 text-[11px] font-semibold text-[#00355F]">
                      {humanBusType(t.bus_type)}
                    </span>
                  </div>
                  <p className="text-xs text-[#42474F]">
                    {t.bus_name} • Layout: <span className="font-mono">{t.layout_template}</span>
                  </p>
                  <div className="flex items-center gap-3 text-sm font-semibold tabular-nums text-[#0D1C2E]">
                    <span>{formatISTTime(t.departure_time)}</span>
                    <span className="inline-flex items-center gap-1 text-xs font-normal text-[#64748B]">
                      <Clock className="h-3.5 w-3.5" /> {formatDuration(t.duration_minutes)}
                    </span>
                    <span>{formatISTTime(t.arrival_time)}</span>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {t.amenities.map((a) => (
                      <span key={a} className="rounded border border-[#E2E8F0] bg-[#F8F9FF] px-2 py-0.5 text-[11px] text-[#42474F]">
                        {a}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="flex items-center justify-between gap-4 border-t border-[#E2E8F0] pt-3 md:flex-col md:items-end md:border-t-0 md:pt-0">
                  <div className="text-right">
                    <div className="font-display text-2xl font-bold tabular-nums text-[#00355F]">
                      {formatINR(t.min_seat_fare)}
                    </div>
                    <div className="text-xs font-semibold text-[#006C53]">
                      {t.available_seats} / {t.total_seats} seats available
                    </div>
                  </div>
                  <Link
                    to={`/trips/${t.trip_id}`}
                    className="inline-flex items-center gap-1.5 rounded-xl bg-[#006C53] px-5 py-2.5 text-sm font-bold text-white hover:bg-[#055744]"
                  >
                    Select Seats <ArrowRight className="h-4 w-4" />
                  </Link>
                </div>
              </article>
            ))
          )}
        </section>
      </div>
    </div>
  );
}
