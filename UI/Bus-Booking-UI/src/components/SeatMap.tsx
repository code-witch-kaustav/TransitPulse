import { Ban, Check, Clock3, Disc, Lock, Sparkles } from 'lucide-react';
import type { SeatItem } from '../types';
import { formatINR } from '../utils/format';

interface Props {
  lowerDeck: SeatItem[];
  upperDeck: SeatItem[];
  hasUpperDeck: boolean;
  selectedSeatIds: string[];
  adjacentSuggestions: string[][];
  onToggleSeat: (seat: SeatItem) => void;
  onSelectSuggestion: (labels: string[]) => void;
}

function SeatButton({
  seat,
  selected,
  onToggle,
}: {
  seat: SeatItem;
  selected: boolean;
  onToggle: (s: SeatItem) => void;
}) {
  const isSleeper = seat.seat_type === 'SLEEPER';
  const clickable = seat.seat_status === 'AVAILABLE' || selected;

  let cls =
    'border-2 border-[#006C53] bg-white text-[#064E3B] hover:bg-[#D1FAE5]/40 cursor-pointer';
  let stateIcon = null;
  let ariaState = 'Available';

  if (selected) {
    cls = 'border-2 border-[#00355F] bg-[#00355F] text-white shadow-sm cursor-pointer';
    stateIcon = <Check className="h-3.5 w-3.5" aria-hidden />;
    ariaState = 'Selected';
  } else if (seat.seat_status === 'HELD') {
    cls = 'border-2 border-dashed border-[#B45309] bg-[#FEF3C7] text-[#78350F] cursor-not-allowed';
    stateIcon = <Clock3 className="h-3.5 w-3.5" aria-hidden />;
    ariaState = seat.held_by_me ? 'Held by you' : 'Temporarily held';
  } else if (seat.seat_status === 'BOOKED') {
    cls = 'border-2 border-[#94A3B8] bg-[#E2E8F0] text-[#475569] cursor-not-allowed opacity-85';
    stateIcon = <Lock className="h-3 w-3" aria-hidden />;
    ariaState = 'Booked';
  } else if (seat.seat_status === 'BLOCKED') {
    cls = 'border-2 border-[#BA1A1A]/50 bg-[#FFDAD6] text-[#93000A] cursor-not-allowed';
    stateIcon = <Ban className="h-3 w-3" aria-hidden />;
    ariaState = 'Blocked by operator';
  }

  return (
    <button
      type="button"
      disabled={!clickable}
      onClick={() => clickable && onToggle(seat)}
      aria-label={`Seat ${seat.seat_label}, ${seat.deck} deck, ${ariaState}, ${formatINR(seat.fare_amount)}`}
      aria-pressed={selected}
      className={`flex flex-col items-center justify-center rounded-lg px-2 transition-all duration-150 ${
        isSleeper ? 'h-16 w-20' : 'h-14 w-14'
      } ${cls}`}
    >
      <div className="flex items-center gap-0.5 font-mono text-xs font-semibold">
        {stateIcon}
        <span>{seat.seat_label}</span>
      </div>
      <span className={`text-[10px] tabular-nums ${selected ? 'text-[#EAF1FF]' : 'text-[#42474F]'}`}>
        {formatINR(seat.fare_amount)}
      </span>
    </button>
  );
}

function DeckGrid({
  title,
  seats,
  selectedSeatIds,
  onToggleSeat,
  showWheel,
}: {
  title: string;
  seats: SeatItem[];
  selectedSeatIds: string[];
  onToggleSeat: (s: SeatItem) => void;
  showWheel?: boolean;
}) {
  const rows = Array.from(new Set(seats.map((s) => s.row_num))).sort((a, b) => a - b);
  const cols = Array.from(new Set(seats.map((s) => s.col_num))).sort((a, b) => a - b);

  return (
    <div className="rounded-xl border border-[#C2C7D1] bg-white p-4">
      <div className="mb-4 flex items-center justify-between border-b border-[#E2E8F0] pb-2">
        <span className="font-display text-sm font-semibold uppercase tracking-wide text-[#00355F]">
          {title}
        </span>
        {showWheel && (
          <span className="inline-flex items-center gap-1 rounded-full bg-[#EFF4FF] px-2.5 py-0.5 text-[11px] font-semibold text-[#42474F]">
            <Disc className="h-3.5 w-3.5" /> Front / Driver
          </span>
        )}
      </div>
      <div className="flex flex-col gap-2.5 overflow-x-auto pb-1">
        {rows.map((r) => (
          <div key={r} className="flex items-center gap-2">
            <span className="w-5 text-center font-mono text-[11px] text-[#64748B]">R{r}</span>
            {cols.map((c) => {
              const seat = seats.find((s) => s.row_num === r && s.col_num === c);
              return (
                <div key={c} className={c === (cols.length === 4 ? 3 : 2) ? 'ml-5' : ''}>
                  {seat ? (
                    <SeatButton
                      seat={seat}
                      selected={selectedSeatIds.includes(seat.trip_seat_id)}
                      onToggle={onToggleSeat}
                    />
                  ) : (
                    <div className="h-14 w-14" />
                  )}
                </div>
              );
            })}
          </div>
        ))}
      </div>
    </div>
  );
}

export function SeatMap({
  lowerDeck,
  upperDeck,
  hasUpperDeck,
  selectedSeatIds,
  adjacentSuggestions,
  onToggleSeat,
  onSelectSuggestion,
}: Props) {
  return (
    <div className="space-y-4">
      {/* Accessible Legend (icon + border style + text + color) */}
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-[#C2C7D1]/70 bg-[#EFF4FF] px-4 py-2.5 text-xs font-medium text-[#0D1C2E]">
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block h-4 w-4 rounded border-2 border-[#006C53] bg-white" />
          Available
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-flex h-4 w-4 items-center justify-center rounded bg-[#00355F] text-white">
            <Check className="h-3 w-3" />
          </span>
          Selected
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-flex h-4 w-4 items-center justify-center rounded border-2 border-dashed border-[#B45309] bg-[#FEF3C7] text-[#78350F]">
            <Clock3 className="h-2.5 w-2.5" />
          </span>
          Held (expiring)
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-flex h-4 w-4 items-center justify-center rounded border border-[#94A3B8] bg-[#E2E8F0] text-[#475569]">
            <Lock className="h-2.5 w-2.5" />
          </span>
          Booked
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-flex h-4 w-4 items-center justify-center rounded border border-[#BA1A1A]/50 bg-[#FFDAD6] text-[#93000A]">
            <Ban className="h-2.5 w-2.5" />
          </span>
          Blocked
        </span>
      </div>

      {/* Adjacent seat suggestion banner for families/groups */}
      {adjacentSuggestions.length > 0 && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#006C53]/30 bg-[#D1FAE5]/50 px-4 py-2.5 text-sm text-[#064E3B]">
          <span className="inline-flex items-center gap-2 font-medium">
            <Sparkles className="h-4 w-4 shrink-0" />
            Travelling together? Adjacent seats available:{' '}
            <strong className="font-mono">{adjacentSuggestions[0].join(', ')}</strong>
          </span>
          <button
            type="button"
            onClick={() => onSelectSuggestion(adjacentSuggestions[0])}
            className="rounded-lg bg-[#006C53] px-3 py-1 text-xs font-semibold text-white hover:bg-[#055744]"
          >
            Select Suggested Seats
          </button>
        </div>
      )}

      <div className={`grid gap-4 ${hasUpperDeck ? 'lg:grid-cols-2' : 'grid-cols-1'}`}>
        <DeckGrid
          title="Lower Deck"
          seats={lowerDeck}
          selectedSeatIds={selectedSeatIds}
          onToggleSeat={onToggleSeat}
          showWheel
        />
        {hasUpperDeck && upperDeck.length > 0 && (
          <DeckGrid
            title="Upper Deck"
            seats={upperDeck}
            selectedSeatIds={selectedSeatIds}
            onToggleSeat={onToggleSeat}
          />
        )}
      </div>
    </div>
  );
}
