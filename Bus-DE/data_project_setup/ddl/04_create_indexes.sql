-- ============================================================================
-- Bus Booking Platform — Neon PostgreSQL DDL (Step 04)
-- Partial unique index for active seat ownership + operational & ETL indexes.
-- ============================================================================

-- CRITICAL INVARIANT: Only one active seat allocation may own a trip_seat_id.
CREATE UNIQUE INDEX IF NOT EXISTS uq_booking_seats_active_trip_seat
    ON raw.booking_seats (trip_seat_id)
    WHERE is_active = TRUE;

-- Search & schedule indexes
CREATE INDEX IF NOT EXISTS idx_stops_city_id ON raw.stops (city_id);
CREATE INDEX IF NOT EXISTS idx_routes_src_dst ON raw.routes (source_city_id, destination_city_id);
CREATE INDEX IF NOT EXISTS idx_routes_stops ON raw.routes (source_stop_id, destination_stop_id);
CREATE INDEX IF NOT EXISTS idx_trips_route_date ON raw.trips (route_id, journey_date, trip_status);
CREATE INDEX IF NOT EXISTS idx_trips_operator ON raw.trips (operator_id);
CREATE INDEX IF NOT EXISTS idx_trips_updated_at ON raw.trips (updated_at);
CREATE INDEX IF NOT EXISTS idx_trip_seats_trip_status ON raw.trip_seats (trip_id, seat_status);
CREATE INDEX IF NOT EXISTS idx_trip_seats_hold_expiry ON raw.trip_seats (seat_status, hold_expires_at)
    WHERE seat_status = 'HELD';
CREATE INDEX IF NOT EXISTS idx_trip_seats_updated_at ON raw.trip_seats (updated_at);

-- Booking, passenger & ticket indexes
CREATE INDEX IF NOT EXISTS idx_bookings_user ON raw.bookings (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_bookings_trip ON raw.bookings (trip_id);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON raw.bookings (booking_status);
CREATE INDEX IF NOT EXISTS idx_bookings_updated_at ON raw.bookings (updated_at);
CREATE INDEX IF NOT EXISTS idx_bp_booking ON raw.booking_passengers (booking_id);
CREATE INDEX IF NOT EXISTS idx_bp_status ON raw.booking_passengers (passenger_status);
CREATE INDEX IF NOT EXISTS idx_bp_updated_at ON raw.booking_passengers (updated_at);
CREATE INDEX IF NOT EXISTS idx_bs_booking ON raw.booking_seats (booking_id);
CREATE INDEX IF NOT EXISTS idx_bs_updated_at ON raw.booking_seats (updated_at);
CREATE INDEX IF NOT EXISTS idx_td_booking ON raw.ticket_documents (booking_id);

-- Payment, refund, notification & outbox indexes
CREATE INDEX IF NOT EXISTS idx_pt_booking ON raw.payment_transactions (booking_id);
CREATE INDEX IF NOT EXISTS idx_pt_status ON raw.payment_transactions (payment_status);
CREATE INDEX IF NOT EXISTS idx_pt_updated_at ON raw.payment_transactions (updated_at);
CREATE INDEX IF NOT EXISTS idx_pa_pt ON raw.payment_attempts (payment_transaction_id);
CREATE INDEX IF NOT EXISTS idx_pa_updated_at ON raw.payment_attempts (updated_at);
CREATE INDEX IF NOT EXISTS idx_rr_booking ON raw.refund_requests (booking_id);
CREATE INDEX IF NOT EXISTS idx_rr_status ON raw.refund_requests (refund_status);
CREATE INDEX IF NOT EXISTS idx_rr_updated_at ON raw.refund_requests (updated_at);
CREATE INDEX IF NOT EXISTS idx_rt_rr ON raw.refund_transactions (refund_request_id);
CREATE INDEX IF NOT EXISTS idx_rt_updated_at ON raw.refund_transactions (updated_at);
CREATE INDEX IF NOT EXISTS idx_notif_user_unread ON raw.notifications (user_id, is_read, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_outbox_pending ON raw.outbox_events (status, created_at)
    WHERE status = 'PENDING';

-- Event-history cursor & entity lookup indexes
CREATE INDEX IF NOT EXISTS idx_beh_booking_ts ON raw.booking_event_history (booking_id, event_timestamp);
CREATE INDEX IF NOT EXISTS idx_beh_seq ON raw.booking_event_history (ingestion_seq);
CREATE INDEX IF NOT EXISTS idx_peh_bp_ts ON raw.passenger_event_history (booking_passenger_id, event_timestamp);
CREATE INDEX IF NOT EXISTS idx_peh_seq ON raw.passenger_event_history (ingestion_seq);
CREATE INDEX IF NOT EXISTS idx_sah_ts_ts ON raw.seat_allocation_history (trip_seat_id, event_timestamp);
CREATE INDEX IF NOT EXISTS idx_sah_seq ON raw.seat_allocation_history (ingestion_seq);
CREATE INDEX IF NOT EXISTS idx_payeh_pt_ts ON raw.payment_event_history (payment_transaction_id, event_timestamp);
CREATE INDEX IF NOT EXISTS idx_payeh_seq ON raw.payment_event_history (ingestion_seq);
CREATE INDEX IF NOT EXISTS idx_reh_rr_ts ON raw.refund_event_history (refund_request_id, event_timestamp);
CREATE INDEX IF NOT EXISTS idx_reh_seq ON raw.refund_event_history (ingestion_seq);
CREATE INDEX IF NOT EXISTS idx_teh_trip_ts ON raw.trip_event_history (trip_id, event_timestamp);
CREATE INDEX IF NOT EXISTS idx_teh_seq ON raw.trip_event_history (ingestion_seq);

-- Provisional refund policy seed tiers (explicitly flagged is_provisional = TRUE)
INSERT INTO raw.refund_policies (
    policy_code, policy_name, min_hours_before_departure, max_hours_before_departure,
    refund_percent, is_provisional, is_active, notes
) VALUES
    ('PROV_24H_PLUS', 'Provisional Standard (>= 24h)', 24, NULL, 90.00, TRUE, TRUE,
     'PROVISIONAL default awaiting business-owner confirmation.'),
    ('PROV_6H_TO_24H', 'Provisional Partial (6h to < 24h)', 6, 24, 50.00, TRUE, TRUE,
     'PROVISIONAL default awaiting business-owner confirmation.'),
    ('PROV_2H_TO_6H', 'Provisional Late (2h to < 6h)', 2, 6, 25.00, TRUE, TRUE,
     'PROVISIONAL default awaiting business-owner confirmation.'),
    ('PROV_UNDER_2H', 'Provisional Cutoff (< 2h)', 0, 2, 0.00, TRUE, TRUE,
     'PROVISIONAL default awaiting business-owner confirmation; ineligible for refund.')
ON CONFLICT (policy_code) DO NOTHING;
