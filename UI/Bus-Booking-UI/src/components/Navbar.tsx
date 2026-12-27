import { BusFront, LogOut, Sparkles, Ticket, UserCircle2 } from 'lucide-react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../store/AuthContext';

export function Navbar({ onOpenAssistant }: { onOpenAssistant: () => void }) {
  const { user, logout } = useAuth();
  const loc = useLocation();
  const navigate = useNavigate();

  const linkCls = (path: string) =>
    `px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
      loc.pathname === path
        ? 'bg-[#EFF4FF] text-[#00355F]'
        : 'text-[#42474F] hover:text-[#00355F] hover:bg-[#EFF4FF]/60'
    }`;

  return (
    <header className="sticky top-0 z-30 border-b border-[#C2C7D1]/70 bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-[#00355F] text-white">
            <BusFront className="h-5 w-5" />
          </div>
          <div>
            <span className="font-display text-lg font-bold tracking-tight text-[#00355F]">
              YatraBus
            </span>
            <span className="hidden text-[11px] font-medium text-[#42474F] sm:block -mt-1">
              West Bengal Intercity
            </span>
          </div>
        </Link>

        <nav className="hidden items-center gap-1 md:flex">
          <Link to="/" className={linkCls('/')}>Search Buses</Link>
          <Link to="/bookings" className={linkCls('/bookings')}>
            <span className="inline-flex items-center gap-1.5">
              <Ticket className="h-4 w-4" /> My Bookings
            </span>
          </Link>
          <Link to="/assistant" className={linkCls('/assistant')}>
            <span className="inline-flex items-center gap-1.5">
              <Sparkles className="h-4 w-4" /> AI Assistant
            </span>
          </Link>
          <button
            type="button"
            onClick={onOpenAssistant}
            className="ml-1 rounded-lg px-3 py-2 text-sm font-medium text-[#006C53] hover:bg-[#D1FAE5]/60"
          >
            Quick Chat
          </button>
        </nav>

        <div className="flex items-center gap-2">
          {user ? (
            <>
              <span className="hidden items-center gap-1.5 rounded-full bg-[#EFF4FF] px-3 py-1.5 text-xs font-semibold text-[#00355F] sm:inline-flex">
                <UserCircle2 className="h-4 w-4" /> {user.full_name}
              </span>
              <button
                type="button"
                onClick={() => {
                  logout();
                  navigate('/');
                }}
                className="inline-flex items-center gap-1 rounded-lg border border-[#C2C7D1] px-3 py-1.5 text-xs font-semibold text-[#42474F] hover:bg-[#F8F9FF]"
              >
                <LogOut className="h-3.5 w-3.5" /> Sign Out
              </button>
            </>
          ) : (
            <Link
              to="/auth"
              className="rounded-lg bg-[#00355F] px-4 py-2 text-sm font-semibold text-white hover:bg-[#0F4C81]"
            >
              Login / Sign Up
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
