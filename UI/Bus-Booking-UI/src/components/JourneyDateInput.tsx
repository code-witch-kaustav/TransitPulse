import { Calendar } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { formatDateDDMMYYYY, parseDDMMYYYYToISO } from '../utils/format';

interface JourneyDateInputProps {
  id?: string;
  value: string; // ISO YYYY-MM-DD
  onChange: (iso: string) => void;
  className?: string;
  compact?: boolean;
  required?: boolean;
}

/**
 * Displays and accepts dates strictly in DD-MM-YYYY format regardless of browser locale,
 * while keeping ISO YYYY-MM-DD as the controlled value for URL params and FastAPI.
 */
export function JourneyDateInput({
  id,
  value,
  onChange,
  className = '',
  compact = false,
  required = false,
}: JourneyDateInputProps) {
  const [text, setText] = useState(() => formatDateDDMMYYYY(value));
  const [invalid, setInvalid] = useState(false);
  const nativeRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setText(formatDateDDMMYYYY(value));
    setInvalid(false);
  }, [value]);

  const commitText = (raw: string) => {
    const trimmed = raw.trim();
    if (!trimmed) {
      setText(formatDateDDMMYYYY(value));
      setInvalid(false);
      return;
    }
    const iso = parseDDMMYYYYToISO(trimmed);
    if (iso) {
      setInvalid(false);
      setText(formatDateDDMMYYYY(iso));
      if (iso !== value) onChange(iso);
    } else {
      setInvalid(true);
    }
  };

  const openPicker = () => {
    const el = nativeRef.current;
    if (!el) return;
    if (typeof el.showPicker === 'function') {
      try {
        el.showPicker();
        return;
      } catch {
        // Fallback below for browsers restricting programmatic showPicker()
      }
    }
    el.focus();
    el.click();
  };

  return (
    <div className={`relative flex items-center ${className}`}>
      <input
        id={id}
        type="text"
        inputMode="numeric"
        placeholder="DD-MM-YYYY"
        value={text}
        required={required}
        aria-invalid={invalid}
        onChange={(e) => {
          const next = e.target.value;
          setText(next);
          if (invalid) setInvalid(false);
          const iso = parseDDMMYYYYToISO(next);
          if (iso && iso !== value) {
            onChange(iso);
          }
        }}
        onBlur={() => commitText(text)}
        onKeyDown={(e) => {
          if (e.key === 'Enter') {
            commitText(text);
          }
        }}
        className={`w-full rounded-xl border bg-[#F8F9FF] pr-10 font-medium tabular-nums focus:outline-none ${
          compact ? 'h-9 rounded-lg px-2.5 text-xs' : 'h-12 px-3 text-sm'
        } ${
          invalid
            ? 'border-[#BA1A1A] focus:border-[#BA1A1A]'
            : 'border-[#C2C7D1] focus:border-[#00355F]'
        }`}
      />
      <button
        type="button"
        onClick={openPicker}
        aria-label="Open calendar"
        title="Pick date (DD-MM-YYYY)"
        className={`absolute right-1.5 flex items-center justify-center rounded-md text-[#42474F] hover:bg-[#EFF4FF] hover:text-[#00355F] ${
          compact ? 'h-6 w-6' : 'h-8 w-8'
        }`}
      >
        <Calendar className={compact ? 'h-3.5 w-3.5' : 'h-4 w-4'} />
      </button>
      <input
        ref={nativeRef}
        type="date"
        tabIndex={-1}
        aria-hidden="true"
        value={value}
        onChange={(e) => {
          if (e.target.value) {
            onChange(e.target.value);
          }
        }}
        className="pointer-events-none absolute right-1.5 bottom-0 h-0 w-0 opacity-0"
      />
    </div>
  );
}
