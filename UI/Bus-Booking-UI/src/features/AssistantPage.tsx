import { AssistantDrawer } from '../components/AssistantDrawer';

export function AssistantPage() {
  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
      <div className="rounded-2xl border border-[#C2C7D1] bg-white p-6 shadow-sm">
        <h1 className="font-display text-2xl font-bold text-[#00355F]">AI Bus Booking Assistant</h1>
        <p className="mt-1 text-sm text-[#42474F]">
          Use the right-side guided chat panel powered by LangGraph + Groq. Only approved FastAPI tools are callable — no direct database access, no unconfirmed bookings, and no merchant refund approvals.
        </p>
        <div className="relative mt-4 min-h-[420px]">
          <AssistantDrawer open onClose={() => undefined} />
        </div>
      </div>
    </div>
  );
}
