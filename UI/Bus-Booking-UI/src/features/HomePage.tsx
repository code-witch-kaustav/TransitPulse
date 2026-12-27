import {
  ArrowLeftRight,
  Bus,
  FileDown,
  MapPin,
  Search,
  ShieldCheck,
  Sparkles,
  Users,
} from 'lucide-react';
import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiRequest } from '../services/api';
import type { City, RouteItem } from '../types';
import { formatDuration, formatINR, tomorrowISO } from '../utils/format';

export function HomePage() {
  const navigate = useNavigate();
  const [cities, setCities] = useState<City[]>([]);
  const [routes, setRoutes] = useState<RouteItem[]>([]);
  const [sourceId, setSourceId] = useState('CTY-KOL');
  const [destId, setDestId] = useState('CTY-DIG');
  const [journeyDate, setJourneyDate] = useState(tomorrowISO());
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiRequest<City[]>('/cities'),
      apiRequest<RouteItem[]>('/routes'),
    ])
      .then(([c, r]) => {
        setCities(c);
        setRoutes(r);
      })
      .catch(() => setError('Unable to reach YatraBus API (:8000). Start FastAPI to search live trips.'))
      .finally(() => setLoading(false));
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (sourceId === destId) {
      setError('Origin and destination cities must be different.');
      return;
    }
    setError(null);
    navigate(`/search?from=${sourceId}&to=${destId}&date=${journeyDate}`);
  };

  const swapCities = () => {
    setSourceId(destId);
    setDestId(sourceId);
  };

  const highlights = [
    { icon: Users, title: 'Family & Group Bookings', desc: 'One Booking ID with individual Ticket IDs per passenger.' },
    { icon: Bus, title: 'Dual-Deck Seat Map', desc: 'Live 2+2, 2+1, sleeper & semi-sleeper layouts with holds.' },
    { icon: FileDown, title: 'PDF & PNG Ticket Cards', desc: 'Download combined PDF, individual PNG cards, or group ZIP.' },
    { icon: ShieldCheck, title: 'BusPay Test Simulator', desc: 'Safe sandbox checkout — never real money or real cards.' },
    { icon: Sparkles, title: 'AI Booking Assistant', desc: 'Guided search & seat checks with explicit confirmation.' },
  ];

  return (
    <div>
      {/* Hero Banner */}
      <section className="bg-gradient-to-br from-[#00355F] via-[#0F4C81] to-[#0D1C2E] px-4 py-14 text-white sm:px-6">
        <div className="mx-auto max-w-6xl">
          <span className="inline-flex items-center gap-1.5 rounded-full bg-white/10 px-3 py-1 text-xs font-semibold text-[#7CD8B8]">
            <MapPin className="h-3.5 w-3.5" /> Kolkata Hub & West Bengal Corridors
          </span>
          <h1 className="mt-4 max-w-3xl font-display text-3xl font-bold tracking-tight sm:text-5xl">
            Travel across West Bengal with confidence and instant digital tickets.
          </h1>
          <p className="mt-3 max-w-2xl text-sm text-[#EAF1FF]/85 sm:text-base">
            Multi-operator intercity booking powered by live seat locks, family/group Ticket IDs, downloadable PDF &amp; PNG ticket cards, and the BusPay test simulator.
          </p>

          {/* Search Card */}
          <form
            onSubmit={handleSearch}
            className="mt-8 rounded-2xl bg-white p-4 text-[#0D1C2E] shadow-xl sm:p-6"
          >
            <div className="grid gap-3 md:grid-cols-[1fr_auto_1fr_200px_auto] md:items-end">
              <div>
                <label htmlFor="from-city" className="mb-1 block text-xs font-semibold uppercase tracking-wide text-[#42474F]">
                  From
                </label>
                <select
                  id="from-city"
                  value={sourceId}
                  onChange={(e) => setSourceId(e.target.value)}
                  className="h-12 w-full rounded-xl border border-[#C2C7D1] bg-[#F8F9FF] px-3 text-sm font-medium focus:border-[#00355F] focus:outline-none"
                >
                  {cities.map((c) => (
                    <option key={c.city_id} value={c.city_id}>
                      {c.city_name}{c.is_hub ? ' (Hub)' : ''}
                    </option>
                  ))}
                </select>
              </div>

              <button
                type="button"
                onClick={swapCities}
                aria-label="Swap origin and destination"
                className="flex h-12 w-12 items-center justify-center self-end rounded-xl border border-[#C2C7D1] bg-[#EFF4FF] text-[#00355F] hover:bg-[#DCE9FF]"
              >
                <ArrowLeftRight className="h-4 w-4" />
              </button>

              <div>
                <label htmlFor="to-city" className="mb-1 block text-xs font-semibold uppercase tracking-wide text-[#42474F]">
                  To
                </label>
                <select
                  id="to-city"
                  value={destId}
                  onChange={(e) => setDestId(e.target.value)}
                  className="h-12 w-full rounded-xl border border-[#C2C7D1] bg-[#F8F9FF] px-3 text-sm font-medium focus:border-[#00355F] focus:outline-none"
                >
                  {cities.map((c) => (
                    <option key={c.city_id} value={c.city_id}>
                      {c.city_name}{c.is_hub ? ' (Hub)' : ''}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label htmlFor="journey-date" className="mb-1 block text-xs font-semibold uppercase tracking-wide text-[#42474F]">
                  Journey Date
                </label>
                <input
                  id="journey-date"
                  type="date"
                  value={journeyDate}
                  onChange={(e) => setJourneyDate(e.target.value)}
                  className="h-12 w-full rounded-xl border border-[#C2C7D1] bg-[#F8F9FF] px-3 text-sm font-medium focus:border-[#00355F] focus:outline-none"
                  required
                />
              </div>

              <button
                type="submit"
                className="inline-flex h-12 items-center justify-center gap-2 rounded-xl bg-[#006C53] px-6 text-sm font-bold text-white transition hover:bg-[#055744]"
              >
                <Search className="h-4 w-4" /> Search Buses
              </button>
            </div>
            {error && <p className="mt-3 text-sm font-medium text-[#BA1A1A]">{error}</p>}
          </form>
        </div>
      </section>

      {/* Popular West Bengal Corridors */}
      <section className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="flex items-end justify-between">
          <div>
            <h2 className="font-display text-2xl font-bold text-[#00355F]">Popular West Bengal Corridors</h2>
            <p className="mt-1 text-sm text-[#42474F]">Dynamic routes &amp; live starting fares from Neon PostgreSQL.</p>
          </div>
        </div>

        {loading ? (
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((k) => (
              <div key={k} className="h-28 animate-pulse rounded-xl border border-[#E2E8F0] bg-white" />
            ))}
          </div>
        ) : (
          <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {routes.slice(0, 9).map((rt) => (
              <button
                key={rt.route_id}
                type="button"
                onClick={() =>
                  navigate(`/search?from=${rt.source_city_id}&to=${rt.destination_city_id}&date=${journeyDate}`)
                }
                className="group flex flex-col justify-between rounded-xl border border-[#C2C7D1]/80 bg-white p-4 text-left shadow-sm transition hover:border-[#00355F] hover:shadow-md"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-display text-base font-bold text-[#0D1C2E] group-hover:text-[#00355F]">
                    {rt.source_city_name} → {rt.destination_city_name}
                  </span>
                  <span className="rounded-full bg-[#EFF4FF] px-2 py-0.5 font-mono text-[11px] font-semibold text-[#00355F]">
                    {rt.route_code}
                  </span>
                </div>
                <div className="mt-3 flex items-end justify-between text-xs text-[#42474F]">
                  <span>
                    {Number(rt.distance_km)} km • ~{formatDuration(rt.estimated_duration_minutes)} • {rt.upcoming_trips_count} trips
                  </span>
                  {rt.min_fare && (
                    <span className="font-display text-base font-bold tabular-nums text-[#006C53]">
                      From {formatINR(rt.min_fare)}
                    </span>
                  )}
                </div>
              </button>
            ))}
          </div>
        )}
      </section>

      {/* Feature Highlight Strip */}
      <section className="border-t border-[#C2C7D1]/60 bg-[#EFF4FF]/60 px-4 py-12 sm:px-6">
        <div className="mx-auto max-w-6xl">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {highlights.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="rounded-xl border border-[#C2C7D1]/70 bg-white p-4">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#EFF4FF] text-[#00355F]">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-3 font-display text-sm font-bold text-[#0D1C2E]">{title}</h3>
                <p className="mt-1 text-xs text-[#42474F]">{desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
