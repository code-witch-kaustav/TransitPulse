import { Send, ShieldCheck, Sparkles, X } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { AI_BASE, apiRequest } from '../services/api';

interface ChatMessage {
  role: 'user' | 'assistant';
  text: string;
  mode?: string;
  suggestedActions?: Array<{ label: string; href: string }>;
}

interface AIChatResp {
  session_id: string;
  reply: string;
  mode: string;
  suggested_actions: Array<{ label: string; href: string }>;
}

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
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'assistant',
      text: 'Hi! Ask me about West Bengal bus routes, seat availability for families/groups (e.g., "Kolkata to Digha tomorrow morning, 3 passengers together"), Booking IDs, tickets, or provisional refund policy.',
    },
  ]);

  if (!open) return null;

  const send = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || loading) return;
    setMessages((prev) => [...prev, { role: 'user', text: trimmed }]);
    setInput('');
    setLoading(true);
    try {
      const resp = await apiRequest<AIChatResp>(
        '/chat',
        {
          method: 'POST',
          body: JSON.stringify({ message: trimmed, session_id: sessionId }),
        },
        AI_BASE
      );
      setSessionId(resp.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: resp.reply,
          mode: resp.mode,
          suggestedActions: resp.suggested_actions,
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: 'The AI assistant service (:8001) is currently offline. You can still search buses, select seats, book, and download tickets normally!',
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-[#C2C7D1] bg-white shadow-2xl">
      <div className="flex items-center justify-between bg-[#00355F] px-4 py-3 text-white">
        <div className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-[#7CD8B8]" />
          <div>
            <h2 className="font-display text-sm font-bold">AI Bus Booking Assistant</h2>
            <p className="text-[11px] text-[#EAF1FF]/80">Domain-scoped • Approved FastAPI tools only</p>
          </div>
        </div>
        <button type="button" onClick={onClose} aria-label="Close AI assistant" className="rounded-lg p-1 hover:bg-white/10">
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="flex items-center gap-1.5 border-b border-[#E2E8F0] bg-[#EFF4FF] px-4 py-2 text-[11px] font-medium text-[#00355F]">
        <ShieldCheck className="h-3.5 w-3.5 text-[#006C53]" />
        Only approved booking actions — no direct database access.
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        {messages.map((m, idx) => (
          <div key={idx} className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}>
            <div
              className={`max-w-[90%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
                m.role === 'user'
                  ? 'bg-[#00355F] text-white'
                  : 'border border-[#E2E8F0] bg-[#F8F9FF] text-[#0D1C2E]'
              }`}
            >
              {m.text}
            </div>
            {m.suggestedActions && m.suggestedActions.length > 0 && (
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {m.suggestedActions.map((act) => (
                  <Link
                    key={act.href + act.label}
                    to={act.href}
                    onClick={onClose}
                    className="rounded-full border border-[#006C53]/40 bg-[#D1FAE5]/60 px-2.5 py-1 text-[11px] font-semibold text-[#064E3B] hover:bg-[#D1FAE5]"
                  >
                    {act.label} →
                  </Link>
                ))}
              </div>
            )}
          </div>
        ))}
        {loading && <p className="text-xs text-[#64748B]">Checking live YatraBus data…</p>}
      </div>

      <form onSubmit={send} className="flex gap-2 border-t border-[#E2E8F0] p-3">
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Kolkata to Digha tomorrow, 3 seats..."
          className="flex-1 rounded-xl border border-[#C2C7D1] px-3 py-2 text-sm focus:border-[#00355F] focus:outline-none"
        />
        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center justify-center rounded-xl bg-[#00355F] px-3.5 text-white hover:bg-[#0F4C81] disabled:opacity-50"
          aria-label="Send message"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
