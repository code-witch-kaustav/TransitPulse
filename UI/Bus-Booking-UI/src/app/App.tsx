import { Sparkles } from 'lucide-react';
import { useState } from 'react';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { AssistantDrawer } from '../components/AssistantDrawer';
import { Navbar } from '../components/Navbar';
import { AssistantPage } from '../features/AssistantPage';
import { AuthPage } from '../features/AuthPage';
import { BookingDetailPage } from '../features/BookingDetailPage';
import { BusPayCheckoutPage } from '../features/BusPayCheckoutPage';
import { HomePage } from '../features/HomePage';
import { MyBookingsPage } from '../features/MyBookingsPage';
import { SearchResultsPage } from '../features/SearchResultsPage';
import { TripBookingPage } from '../features/TripBookingPage';
import { AuthProvider } from '../store/AuthContext';

export function App() {
  const [drawerOpen, setDrawerOpen] = useState(false);

  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="flex min-h-screen flex-col">
          <Navbar onOpenAssistant={() => setDrawerOpen(true)} />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<HomePage />} />
              <Route path="/search" element={<SearchResultsPage />} />
              <Route path="/trips/:tripId" element={<TripBookingPage />} />
              <Route path="/checkout/:bookingId" element={<BusPayCheckoutPage />} />
              <Route path="/bookings" element={<MyBookingsPage />} />
              <Route path="/bookings/:bookingId" element={<BookingDetailPage />} />
              <Route path="/assistant" element={<AssistantPage />} />
              <Route path="/auth" element={<AuthPage />} />
            </Routes>
          </main>

          <footer className="border-t border-[#C2C7D1]/70 bg-white px-4 py-4 text-center text-xs text-[#42474F]">
            YatraBus — West Bengal Bus Booking Platform • BusPay is a <strong>TEST PAYMENT SIMULATOR</strong> (no real money). Refund defaults are provisional.
          </footer>

          <button
            type="button"
            onClick={() => setDrawerOpen(true)}
            className="fixed bottom-5 right-5 z-40 inline-flex items-center gap-2 rounded-full bg-[#00355F] px-5 py-3 text-sm font-bold text-white shadow-lg transition hover:bg-[#0F4C81]"
          >
            <Sparkles className="h-4 w-4 text-[#7CD8B8]" /> Ask AI Assistant
          </button>

          <AssistantDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} />
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
