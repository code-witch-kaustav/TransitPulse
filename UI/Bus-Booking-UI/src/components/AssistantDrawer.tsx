import { GripVertical, Maximize2, Minimize2, Send, ShieldCheck, Sparkles, X } from 'lucide-react';
import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { AI_BASE, ensureFreshAccessToken } from '../services/api';
import { ChatMarkdown } from './ChatMarkdown';

const DRAWER_WIDTH_KEY = 'yatrabus_ai_drawer_width';
const MIN_WIDTH = 360;
const DEFAULT_WIDTH = 480;
const WIDE_WIDTH = 760;

interface ChatMessage {
  role: 'user' | 'assistant';
  text: string;
  mode?: string;
  streaming?: boolean;
  suggestedActions?: Array<{ label: string; href: string }>;
}

interface StreamEvent {
  type: 'status' | 'token' | 'done';
  text?: string;
  session_id?: string;
  mode?: string;
  suggested_actions?: Array<{ label: string; href: string }>;
}

const STARTER_PROMPTS = [
  'Check my booking status',
  'Kolkata to Digha tomorrow, 2 seats',
  'Explain provisional refund policy',
];

export function AssistantDrawer({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [statusText, setStatusText] = useState<string | null>(null);
  const [drawerWidth, setDrawerWidth] = useState<number>(() => {
    const saved = Number(localStorage.getItem(DRAWER_WIDTH_KEY));
    return Number.isFinite(saved) && saved >= MIN_WIDTH ? saved : DEFAULT_WIDTH;
  });
  const [isDragging, setIsDragging] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      text:
        'Hi! I am your **YatraBus AI Assistant**.\n\n' +
        '- Search West Bengal buses (e.g. *Kolkata to Digha on 12-01-2027, 2 seats*)\n' +
        '- Check any Booking ID like `BK-20270101-T5QKPH`\n' +
        '- Review ticket downloads or **provisional** refund rules',
    },
  ]);

  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
  }, [messages, statusText]);

  useEffect(() => {
    if (!isDragging) return;
    const onMove = (e: MouseEvent) => {
      const maxWidth = Math.max(MIN_WIDTH, Math.floor(window.innerWidth * 0.92));
      const next = Math.min(maxWidth, Math.max(MIN_WIDTH, window.innerWidth - e.clientX));
      setDrawerWidth(next);
    };
    const onUp = () => {
      setIsDragging(false);
    };
    document.body.style.userSelect = 'none';
    document.body.style.cursor = 'col-resize';
    window.addEventListener('mousemove', onMove);
    window.addEventListener('mouseup', onUp);
    return () => {
      document.body.style.userSelect = '';
      document.body.style.cursor = '';
      window.removeEventListener('mousemove', onMove);
      window.removeEventListener('mouseup', onUp);
    };
  }, [isDragging]);

  useEffect(() => {
    localStorage.setItem(DRAWER_WIDTH_KEY, String(drawerWidth));
  }, [drawerWidth]);

  if (!open) return null;

  const isExpanded = drawerWidth >= 640;
  const toggleExpand = () => {
    const maxWidth = Math.max(MIN_WIDTH, Math.floor(window.innerWidth * 0.92));
    setDrawerWidth(isExpanded ? DEFAULT_WIDTH : Math.min(WIDE_WIDTH, maxWidth));
  };

  const sendMessage = async (rawText: string) => {
    const trimmed = rawText.trim();
    if (!trimmed || loading) return;

    const assistantIdx = messages.length + 1;
    setMessages((prev) => [
      ...prev,
      { role: 'user', text: trimmed },
      { role: 'assistant', text: '', streaming: true },
    ]);
    setInput('');
    setLoading(true);
    setStatusText('Thinking…');

    try {
      const token = await ensureFreshAccessToken();
      const headers: Record<string, string> = { 'Content-Type': 'application/json' };
      if (token) headers.Authorization = `Bearer ${token}`;

      const resp = await fetch(`${AI_BASE}/chat/stream`, {
        method: 'POST',
        headers,
        body: JSON.stringify({ message: trimmed, session_id: sessionId }),
      });

      if (!resp.ok || !resp.body) {
        throw new Error(`Stream error (${resp.status})`);
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';
      let accumulated = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });

        const frames = buffer.split('\n\n');
        buffer = frames.pop() ?? '';

        for (const frame of frames) {
          const dataLine = frame
            .split('\n')
            .find((ln) => ln.startsWith('data: '));
          if (!dataLine) continue;

          const evt = JSON.parse(dataLine.slice(6)) as StreamEvent;
          if (evt.type === 'status' && evt.text) {
            setStatusText(evt.text);
          } else if (evt.type === 'token' && evt.text) {
            setStatusText(null);
            accumulated += evt.text;
            const snapshot = accumulated;
            setMessages((prev) =>
              prev.map((m, i) => (i === assistantIdx ? { ...m, text: snapshot, streaming: true } : m))
            );
          } else if (evt.type === 'done') {
            if (evt.session_id) setSessionId(evt.session_id);
            setStatusText(null);
            setMessages((prev) =>
              prev.map((m, i) =>
                i === assistantIdx
                  ? {
                      ...m,
                      text: accumulated || m.text,
                      mode: evt.mode,
                      streaming: false,
                      suggestedActions: evt.suggested_actions,
                    }
                  : m
              )
            );
          }
        }
      }
    } catch {
      setStatusText(null);
      setMessages((prev) =>
        prev.map((m, i) =>
          i === assistantIdx
            ? {
                ...m,
                text: 'The AI assistant service (`:8001`) is currently offline or restarting. You can still search buses, select seats, book, and download tickets normally.',
                streaming: false,
              }
            : m
        )
      );
    } finally {
      setStatusText(null);
      setLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    void sendMessage(input);
  };

  return (
    <div
      style={{ width: `min(100vw, ${drawerWidth}px)` }}
      className="fixed inset-y-0 right-0 z-50 flex flex-col border-l border-[#C2C7D1] bg-white shadow-2xl"
    >
      {/* Left-edge drag slider to resize the AI drawer */}
      <div
        role="separator"
        aria-orientation="vertical"
        aria-label="Drag to resize AI assistant width"
        title="Drag left/right to resize"
        onMouseDown={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDoubleClick={toggleExpand}
        className={`group absolute inset-y-0 -left-2 z-10 flex w-4 cursor-col-resize items-center justify-center ${
          isDragging ? 'bg-[#006C53]/15' : 'hover:bg-[#00355F]/10'
        }`}
      >
        <span
          className={`flex h-12 w-3.5 items-center justify-center rounded-full border shadow-sm transition ${
            isDragging
              ? 'border-[#006C53] bg-[#006C53] text-white'
              : 'border-[#C2C7D1] bg-white text-[#64748B] group-hover:border-[#00355F] group-hover:text-[#00355F]'
          }`}
        >
          <GripVertical className="h-3.5 w-3.5" />
        </span>
      </div>

      <div className="flex items-center justify-between bg-gradient-to-r from-[#00355F] to-[#0F4C81] px-4 py-3 text-white">
        <div className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-full bg-white/15">
            <Sparkles className="h-4 w-4 text-[#7CD8B8]" />
          </span>
          <div>
            <h2 className="font-display text-sm font-bold leading-tight">AI Bus Booking Assistant</h2>
            <p className="text-[11px] text-[#EAF1FF]/80">Live streaming • Drag left edge to resize</p>
          </div>
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={toggleExpand}
            aria-label={isExpanded ? 'Compact width' : 'Expand width'}
            title={isExpanded ? 'Compact width' : 'Expand width'}
            className="rounded-lg p-1.5 hover:bg-white/10"
          >
            {isExpanded ? <Minimize2 className="h-4 w-4" /> : <Maximize2 className="h-4 w-4" />}
          </button>
          <button type="button" onClick={onClose} aria-label="Close AI assistant" className="rounded-lg p-1 hover:bg-white/10">
            <X className="h-5 w-5" />
          </button>
        </div>
      </div>

      <div className="flex items-center gap-1.5 border-b border-[#E2E8F0] bg-[#EFF4FF] px-4 py-2 text-[11px] font-medium text-[#00355F]">
        <ShieldCheck className="h-3.5 w-3.5 shrink-0 text-[#006C53]" />
        Only approved booking actions — no direct database access.
      </div>

      <div className="flex-1 space-y-4 overflow-y-auto px-4 py-4">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}>
            {m.role === 'user' ? (
              <div className="max-w-[85%] rounded-2xl rounded-br-sm bg-[#00355F] px-3.5 py-2.5 text-[13.5px] leading-relaxed text-white shadow-sm">
                {m.text}
              </div>
            ) : (
              <div className="flex w-full items-start gap-2.5">
                <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-[#00355F] to-[#006C53] text-white shadow-sm">
                  <Sparkles className={`h-3.5 w-3.5 ${m.streaming ? 'animate-spin' : ''}`} />
                </span>
                <div className="min-w-0 flex-1 rounded-2xl rounded-tl-sm border border-[#E2E8F0] bg-[#F8FAFF] px-3.5 py-2.5 shadow-sm">
                  {m.text ? (
                    <ChatMarkdown text={m.text} streaming={m.streaming} />
                  ) : (
                    <div className="flex items-center gap-2 py-1 text-xs font-medium text-[#475569]">
                      <span className="inline-flex gap-1">
                        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#006C53]" />
                        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#006C53] [animation-delay:120ms]" />
                        <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#006C53] [animation-delay:240ms]" />
                      </span>
                      <span>{statusText ?? 'Thinking…'}</span>
                    </div>
                  )}
                  {m.mode && !m.streaming && (
                    <div className="mt-2 flex items-center gap-1.5 border-t border-[#E2E8F0]/80 pt-1.5 text-[10px] font-medium uppercase tracking-wide text-[#64748B]">
                      <span>{m.mode === 'groq' ? 'Groq Live' : m.mode === 'guardrail' ? 'Guardrail' : 'Verified Tool'}</span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {m.suggestedActions && m.suggestedActions.length > 0 && (
              <div className="mt-2 flex flex-wrap gap-1.5 pl-9">
                {m.suggestedActions.map((act) => (
                  <Link
                    key={act.href + act.label}
                    to={act.href}
                    onClick={onClose}
                    className="rounded-full border border-[#006C53]/40 bg-[#D1FAE5]/70 px-3 py-1 text-[11px] font-semibold text-[#064E3B] transition hover:bg-[#D1FAE5]"
                  >
                    {act.label} →
                  </Link>
                ))}
              </div>
            )}
          </div>
        ))}

        {messages.length === 1 && !loading && (
          <div className="flex flex-wrap gap-1.5 pl-9">
            {STARTER_PROMPTS.map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => void sendMessage(p)}
                className="rounded-full border border-[#C2C7D1] bg-white px-3 py-1.5 text-[11.5px] font-medium text-[#00355F] transition hover:border-[#00355F] hover:bg-[#EFF4FF]"
              >
                {p}
              </button>
            ))}
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form onSubmit={handleSubmit} className="flex gap-2 border-t border-[#E2E8F0] bg-white p-3">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about routes, seats, or BK-..."
          className="flex-1 rounded-xl border border-[#C2C7D1] bg-[#F8FAFF] px-3.5 py-2.5 text-sm focus:border-[#00355F] focus:bg-white focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center justify-center rounded-xl bg-[#00355F] px-3.5 text-white transition hover:bg-[#0F4C81] disabled:opacity-50"
          aria-label="Send message"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
