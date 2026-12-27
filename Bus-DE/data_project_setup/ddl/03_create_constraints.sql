-- ============================================================================
-- Bus Booking Platform — Neon PostgreSQL DDL (Step 03)
-- Unique constraints, Foreign Keys, CHECK constraints,
-- transaction-safe ingestion_seq allocator, updated_at trigger,
-- and append-only event-history immutability triggers.
-- Safe to re-run (idempotent DO blocks / CREATE OR REPLACE).
-- ============================================================================

-- Seed event stream counter rows (idempotent)
INSERT INTO raw.event_ingestion_counters (stream_name, last_seq)
VALUES
    ('booking_event_history', 0),
    ('passenger_event_history', 0),
    ('seat_allocation_history', 0),
    ('payment_event_history', 0),
    ('refund_event_history', 0),
    ('trip_event_history', 0)
ON CONFLICT (stream_name) DO NOTHING;

-- Transaction-safe commit-ordered sequence allocator.
-- Holds a row lock on the counter row until transaction commit/rollback,
-- preventing late-committing lower sequence numbers from skipping past the cursor.
CREATE OR REPLACE FUNCTION raw.next_ingestion_seq(p_stream_name TEXT)
RETURNS BIGINT
LANGUAGE plpgsql
AS $$
DECLARE
    v_seq BIGINT;
BEGIN
    UPDATE raw.event_ingestion_counters
       SET last_seq = last_seq + 1,
           updated_at = now()
     WHERE stream_name = p_stream_name
    RETURNING last_seq INTO v_seq;

    IF v_seq IS NULL THEN
        RAISE EXCEPTION 'Unknown event ingestion stream: %', p_stream_name;
    END IF;

    RETURN v_seq;
END;
$$;

-- Trigger helper to auto-assign ingestion_seq when NULL
CREATE OR REPLACE FUNCTION raw.assign_event_ingestion_seq()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF NEW.ingestion_seq IS NULL THEN
        NEW.ingestion_seq := raw.next_ingestion_seq(TG_TABLE_NAME);
    END IF;
    RETURN NEW;
END;
$$;

-- Trigger helper blocking UPDATE and DELETE on immutable event history tables
CREATE OR REPLACE FUNCTION raw.prevent_event_history_mutation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'Table %.% is append-only; % operations are forbidden.',
        TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP;
END;
$$;

-- Trigger helper updating updated_at on mutable tables
CREATE OR REPLACE FUNCTION raw.set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at := now();
    RETURN NEW;
END;
$$;

-- Helper procedure-style idempotent constraint adder
DO $$
DECLARE
    c_sql TEXT;
    constraints TEXT[] := ARRAY[
        -- Unique natural/business keys
        'ALTER TABLE raw.users ADD CONSTRAINT uq_users_email UNIQUE (email)',
        'ALTER TABLE raw.cities ADD CONSTRAINT uq_cities_name UNIQUE (city_name)',
        'ALTER TABLE raw.operators ADD CONSTRAINT uq_operators_code UNIQUE (operator_code)',
        'ALTER TABLE raw.routes ADD CONSTRAINT uq_routes_code UNIQUE (route_code)',
        'ALTER TABLE raw.buses ADD CONSTRAINT uq_buses_reg_ref UNIQUE (registration_ref)',
        'ALTER TABLE raw.trip_seats ADD CONSTRAINT uq_trip_seats_trip_label UNIQUE (trip_id, seat_label)',
        'ALTER TABLE raw.seat_holds ADD CONSTRAINT uq_seat_holds_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.bookings ADD CONSTRAINT uq_bookings_reference UNIQUE (booking_reference)',
        'ALTER TABLE raw.bookings ADD CONSTRAINT uq_bookings_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.booking_passengers ADD CONSTRAINT uq_bp_ticket_id UNIQUE (ticket_id)',
        'ALTER TABLE raw.booking_passengers ADD CONSTRAINT uq_bp_qr_hash UNIQUE (qr_token_hash)',
        'ALTER TABLE raw.refund_policies ADD CONSTRAINT uq_refund_policies_code UNIQUE (policy_code)',
        'ALTER TABLE raw.payment_transactions ADD CONSTRAINT uq_pay_tx_ref UNIQUE (payment_reference)',
        'ALTER TABLE raw.payment_transactions ADD CONSTRAINT uq_pay_tx_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.payment_attempts ADD CONSTRAINT uq_pay_att_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.payment_attempts ADD CONSTRAINT uq_pay_att_tx_num UNIQUE (payment_transaction_id, attempt_number)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT uq_refund_req_ref UNIQUE (refund_reference)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT uq_refund_req_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.refund_transactions ADD CONSTRAINT uq_refund_tx_ref UNIQUE (simulator_refund_ref)',
        'ALTER TABLE raw.refund_transactions ADD CONSTRAINT uq_refund_tx_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.webhook_delivery_logs ADD CONSTRAINT uq_webhook_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.outbox_events ADD CONSTRAINT uq_outbox_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.booking_event_history ADD CONSTRAINT uq_beh_seq UNIQUE (ingestion_seq)',
        'ALTER TABLE raw.booking_event_history ADD CONSTRAINT uq_beh_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.passenger_event_history ADD CONSTRAINT uq_peh_seq UNIQUE (ingestion_seq)',
        'ALTER TABLE raw.passenger_event_history ADD CONSTRAINT uq_peh_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.seat_allocation_history ADD CONSTRAINT uq_sah_seq UNIQUE (ingestion_seq)',
        'ALTER TABLE raw.seat_allocation_history ADD CONSTRAINT uq_sah_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.payment_event_history ADD CONSTRAINT uq_payeh_seq UNIQUE (ingestion_seq)',
        'ALTER TABLE raw.payment_event_history ADD CONSTRAINT uq_payeh_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.refund_event_history ADD CONSTRAINT uq_reh_seq UNIQUE (ingestion_seq)',
        'ALTER TABLE raw.refund_event_history ADD CONSTRAINT uq_reh_idem UNIQUE (idempotency_key)',
        'ALTER TABLE raw.trip_event_history ADD CONSTRAINT uq_teh_seq UNIQUE (ingestion_seq)',
        'ALTER TABLE raw.trip_event_history ADD CONSTRAINT uq_teh_idem UNIQUE (idempotency_key)',

        -- CHECK constraints
        'ALTER TABLE raw.users ADD CONSTRAINT ck_users_role CHECK (role IN (''passenger'', ''merchant'', ''admin''))',
        'ALTER TABLE raw.passengers ADD CONSTRAINT ck_passengers_age CHECK (age BETWEEN 1 AND 120)',
        'ALTER TABLE raw.stops ADD CONSTRAINT ck_stops_type CHECK (stop_type IN (''BOARDING'', ''DROPPING'', ''BOTH''))',
        'ALTER TABLE raw.routes ADD CONSTRAINT ck_routes_diff_city CHECK (source_city_id <> destination_city_id)',
        'ALTER TABLE raw.routes ADD CONSTRAINT ck_routes_dist CHECK (distance_km > 0 AND estimated_duration_minutes > 0)',
        'ALTER TABLE raw.buses ADD CONSTRAINT ck_buses_seats CHECK (total_seats > 0)',
        'ALTER TABLE raw.buses ADD CONSTRAINT ck_buses_layout CHECK (layout_template IN (''SEATER_2X2'', ''SEATER_2X1'', ''SLEEPER_DUAL_DECK'', ''SEMI_SLEEPER_DUAL_DECK''))',
        'ALTER TABLE raw.trips ADD CONSTRAINT ck_trips_times CHECK (arrival_time > departure_time)',
        'ALTER TABLE raw.trips ADD CONSTRAINT ck_trips_fare CHECK (base_fare >= 0)',
        'ALTER TABLE raw.trips ADD CONSTRAINT ck_trips_status CHECK (trip_status IN (''SCHEDULED'', ''BOARDING'', ''DEPARTED'', ''COMPLETED'', ''CANCELLED''))',
        'ALTER TABLE raw.trip_seats ADD CONSTRAINT ck_trip_seats_deck CHECK (deck IN (''LOWER'', ''UPPER''))',
        'ALTER TABLE raw.trip_seats ADD CONSTRAINT ck_trip_seats_type CHECK (seat_type IN (''SEATER'', ''SLEEPER'', ''SEMI_SLEEPER''))',
        'ALTER TABLE raw.trip_seats ADD CONSTRAINT ck_trip_seats_status CHECK (seat_status IN (''AVAILABLE'', ''HELD'', ''BOOKED'', ''BLOCKED''))',
        'ALTER TABLE raw.trip_seats ADD CONSTRAINT ck_trip_seats_fare CHECK (fare_amount >= 0)',
        'ALTER TABLE raw.seat_holds ADD CONSTRAINT ck_seat_holds_status CHECK (status IN (''ACTIVE'', ''CONVERTED'', ''RELEASED'', ''EXPIRED''))',
        'ALTER TABLE raw.bookings ADD CONSTRAINT ck_bookings_status CHECK (booking_status IN (''PENDING_PAYMENT'', ''CONFIRMED'', ''PARTIALLY_CANCELLED'', ''CANCELLED'', ''EXPIRED'', ''FAILED''))',
        'ALTER TABLE raw.bookings ADD CONSTRAINT ck_bookings_amounts CHECK (gross_amount >= 0 AND discount_amount >= 0 AND net_amount >= 0 AND refunded_amount >= 0 AND passenger_count >= 1)',
        'ALTER TABLE raw.booking_passengers ADD CONSTRAINT ck_bp_age CHECK (passenger_age BETWEEN 1 AND 120)',
        'ALTER TABLE raw.booking_passengers ADD CONSTRAINT ck_bp_fare CHECK (fare_amount >= 0)',
        'ALTER TABLE raw.booking_passengers ADD CONSTRAINT ck_bp_status CHECK (passenger_status IN (''PENDING_PAYMENT'', ''CONFIRMED'', ''CANCELLATION_PENDING'', ''CANCELLED''))',
        'ALTER TABLE raw.booking_seats ADD CONSTRAINT ck_bs_status CHECK (allocation_status IN (''HELD'', ''CONFIRMED'', ''RELEASED'', ''CANCELLED''))',
        'ALTER TABLE raw.ticket_documents ADD CONSTRAINT ck_td_type CHECK (document_type IN (''COMBINED_PDF'', ''TICKET_CARD_PNG'', ''TICKET_CARD_JPEG'', ''TICKET_CARDS_ZIP''))',
        'ALTER TABLE raw.ticket_documents ADD CONSTRAINT ck_td_status CHECK (status IN (''ACTIVE'', ''SUPERSEDED'', ''REVOKED''))',
        'ALTER TABLE raw.refund_policies ADD CONSTRAINT ck_rp_pct CHECK (refund_percent BETWEEN 0 AND 100)',
        'ALTER TABLE raw.payment_transactions ADD CONSTRAINT ck_pay_tx_amounts CHECK (amount >= 0 AND refunded_amount >= 0 AND refunded_amount <= amount)',
        'ALTER TABLE raw.payment_transactions ADD CONSTRAINT ck_pay_tx_status CHECK (payment_status IN (''CREATED'', ''PENDING'', ''SUCCESS'', ''FAILED'', ''DECLINED'', ''EXPIRED'', ''PARTIALLY_REFUNDED'', ''REFUNDED''))',
        'ALTER TABLE raw.payment_attempts ADD CONSTRAINT ck_pay_att_scenario CHECK (simulated_scenario IN (''SUCCESS'', ''FAILED'', ''PENDING'', ''DECLINED'', ''EXPIRED''))',
        'ALTER TABLE raw.payment_attempts ADD CONSTRAINT ck_pay_att_status CHECK (attempt_status IN (''INITIATED'', ''PENDING'', ''SUCCESS'', ''FAILED'', ''DECLINED'', ''EXPIRED''))',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT ck_ref_req_amounts CHECK (requested_amount >= 0 AND eligible_amount >= 0 AND refund_percent_applied BETWEEN 0 AND 100)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT ck_ref_req_status CHECK (refund_status IN (''PENDING_APPROVAL'', ''APPROVED'', ''PROCESSING'', ''REFUNDED'', ''REJECTED'', ''FAILED''))',
        'ALTER TABLE raw.refund_transactions ADD CONSTRAINT ck_ref_tx_amount CHECK (amount >= 0)',
        'ALTER TABLE raw.refund_transactions ADD CONSTRAINT ck_ref_tx_status CHECK (refund_tx_status IN (''PROCESSING'', ''REFUNDED'', ''FAILED''))',
        'ALTER TABLE raw.notifications ADD CONSTRAINT ck_notif_role CHECK (audience_role IN (''passenger'', ''merchant'', ''admin''))',
        'ALTER TABLE raw.webhook_delivery_logs ADD CONSTRAINT ck_webhook_status CHECK (processing_status IN (''ACCEPTED'', ''DUPLICATE_IGNORED'', ''REJECTED'', ''ERROR''))',
        'ALTER TABLE raw.outbox_events ADD CONSTRAINT ck_outbox_status CHECK (status IN (''PENDING'', ''PUBLISHED'', ''FAILED''))',

        -- Foreign Keys
        'ALTER TABLE raw.passengers ADD CONSTRAINT fk_passengers_owner FOREIGN KEY (owner_user_id) REFERENCES raw.users (user_id)',
        'ALTER TABLE raw.stops ADD CONSTRAINT fk_stops_city FOREIGN KEY (city_id) REFERENCES raw.cities (city_id)',
        'ALTER TABLE raw.routes ADD CONSTRAINT fk_routes_src_city FOREIGN KEY (source_city_id) REFERENCES raw.cities (city_id)',
        'ALTER TABLE raw.routes ADD CONSTRAINT fk_routes_dst_city FOREIGN KEY (destination_city_id) REFERENCES raw.cities (city_id)',
        'ALTER TABLE raw.routes ADD CONSTRAINT fk_routes_src_stop FOREIGN KEY (source_stop_id) REFERENCES raw.stops (stop_id)',
        'ALTER TABLE raw.routes ADD CONSTRAINT fk_routes_dst_stop FOREIGN KEY (destination_stop_id) REFERENCES raw.stops (stop_id)',
        'ALTER TABLE raw.buses ADD CONSTRAINT fk_buses_operator FOREIGN KEY (operator_id) REFERENCES raw.operators (operator_id)',
        'ALTER TABLE raw.trips ADD CONSTRAINT fk_trips_route FOREIGN KEY (route_id) REFERENCES raw.routes (route_id)',
        'ALTER TABLE raw.trips ADD CONSTRAINT fk_trips_bus FOREIGN KEY (bus_id) REFERENCES raw.buses (bus_id)',
        'ALTER TABLE raw.trips ADD CONSTRAINT fk_trips_operator FOREIGN KEY (operator_id) REFERENCES raw.operators (operator_id)',
        'ALTER TABLE raw.trip_seats ADD CONSTRAINT fk_ts_trip FOREIGN KEY (trip_id) REFERENCES raw.trips (trip_id)',
        'ALTER TABLE raw.trip_seats ADD CONSTRAINT fk_ts_held_user FOREIGN KEY (held_by_user_id) REFERENCES raw.users (user_id)',
        'ALTER TABLE raw.seat_holds ADD CONSTRAINT fk_sh_trip FOREIGN KEY (trip_id) REFERENCES raw.trips (trip_id)',
        'ALTER TABLE raw.seat_holds ADD CONSTRAINT fk_sh_user FOREIGN KEY (user_id) REFERENCES raw.users (user_id)',
        'ALTER TABLE raw.bookings ADD CONSTRAINT fk_bookings_user FOREIGN KEY (user_id) REFERENCES raw.users (user_id)',
        'ALTER TABLE raw.bookings ADD CONSTRAINT fk_bookings_trip FOREIGN KEY (trip_id) REFERENCES raw.trips (trip_id)',
        'ALTER TABLE raw.bookings ADD CONSTRAINT fk_bookings_bstop FOREIGN KEY (boarding_stop_id) REFERENCES raw.stops (stop_id)',
        'ALTER TABLE raw.bookings ADD CONSTRAINT fk_bookings_dstop FOREIGN KEY (dropping_stop_id) REFERENCES raw.stops (stop_id)',
        'ALTER TABLE raw.bookings ADD CONSTRAINT fk_bookings_hold FOREIGN KEY (hold_id) REFERENCES raw.seat_holds (hold_id)',
        'ALTER TABLE raw.booking_passengers ADD CONSTRAINT fk_bp_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.booking_passengers ADD CONSTRAINT fk_bp_profile FOREIGN KEY (passenger_profile_id) REFERENCES raw.passengers (passenger_id)',
        'ALTER TABLE raw.booking_passengers ADD CONSTRAINT fk_bp_trip_seat FOREIGN KEY (trip_seat_id) REFERENCES raw.trip_seats (trip_seat_id)',
        'ALTER TABLE raw.booking_seats ADD CONSTRAINT fk_bs_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.booking_seats ADD CONSTRAINT fk_bs_bp FOREIGN KEY (booking_passenger_id) REFERENCES raw.booking_passengers (booking_passenger_id)',
        'ALTER TABLE raw.booking_seats ADD CONSTRAINT fk_bs_trip FOREIGN KEY (trip_id) REFERENCES raw.trips (trip_id)',
        'ALTER TABLE raw.booking_seats ADD CONSTRAINT fk_bs_ts FOREIGN KEY (trip_seat_id) REFERENCES raw.trip_seats (trip_seat_id)',
        'ALTER TABLE raw.ticket_documents ADD CONSTRAINT fk_td_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.ticket_documents ADD CONSTRAINT fk_td_bp FOREIGN KEY (booking_passenger_id) REFERENCES raw.booking_passengers (booking_passenger_id)',
        'ALTER TABLE raw.payment_transactions ADD CONSTRAINT fk_pt_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.payment_transactions ADD CONSTRAINT fk_pt_user FOREIGN KEY (user_id) REFERENCES raw.users (user_id)',
        'ALTER TABLE raw.payment_attempts ADD CONSTRAINT fk_pa_pt FOREIGN KEY (payment_transaction_id) REFERENCES raw.payment_transactions (payment_transaction_id)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT fk_rr_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT fk_rr_bp FOREIGN KEY (booking_passenger_id) REFERENCES raw.booking_passengers (booking_passenger_id)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT fk_rr_pt FOREIGN KEY (payment_transaction_id) REFERENCES raw.payment_transactions (payment_transaction_id)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT fk_rr_req_user FOREIGN KEY (requested_by_user_id) REFERENCES raw.users (user_id)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT fk_rr_rev_user FOREIGN KEY (reviewed_by_user_id) REFERENCES raw.users (user_id)',
        'ALTER TABLE raw.refund_requests ADD CONSTRAINT fk_rr_policy FOREIGN KEY (policy_id) REFERENCES raw.refund_policies (policy_id)',
        'ALTER TABLE raw.refund_transactions ADD CONSTRAINT fk_rt_rr FOREIGN KEY (refund_request_id) REFERENCES raw.refund_requests (refund_request_id)',
        'ALTER TABLE raw.refund_transactions ADD CONSTRAINT fk_rt_pt FOREIGN KEY (payment_transaction_id) REFERENCES raw.payment_transactions (payment_transaction_id)',
        'ALTER TABLE raw.refund_transactions ADD CONSTRAINT fk_rt_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.notifications ADD CONSTRAINT fk_notif_user FOREIGN KEY (user_id) REFERENCES raw.users (user_id)',
        'ALTER TABLE raw.webhook_delivery_logs ADD CONSTRAINT fk_wh_pt FOREIGN KEY (payment_transaction_id) REFERENCES raw.payment_transactions (payment_transaction_id)',
        'ALTER TABLE raw.booking_event_history ADD CONSTRAINT fk_beh_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.passenger_event_history ADD CONSTRAINT fk_peh_bp FOREIGN KEY (booking_passenger_id) REFERENCES raw.booking_passengers (booking_passenger_id)',
        'ALTER TABLE raw.passenger_event_history ADD CONSTRAINT fk_peh_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.seat_allocation_history ADD CONSTRAINT fk_sah_trip FOREIGN KEY (trip_id) REFERENCES raw.trips (trip_id)',
        'ALTER TABLE raw.seat_allocation_history ADD CONSTRAINT fk_sah_ts FOREIGN KEY (trip_seat_id) REFERENCES raw.trip_seats (trip_seat_id)',
        'ALTER TABLE raw.payment_event_history ADD CONSTRAINT fk_payeh_pt FOREIGN KEY (payment_transaction_id) REFERENCES raw.payment_transactions (payment_transaction_id)',
        'ALTER TABLE raw.payment_event_history ADD CONSTRAINT fk_payeh_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.refund_event_history ADD CONSTRAINT fk_reh_rr FOREIGN KEY (refund_request_id) REFERENCES raw.refund_requests (refund_request_id)',
        'ALTER TABLE raw.refund_event_history ADD CONSTRAINT fk_reh_booking FOREIGN KEY (booking_id) REFERENCES raw.bookings (booking_id)',
        'ALTER TABLE raw.trip_event_history ADD CONSTRAINT fk_teh_trip FOREIGN KEY (trip_id) REFERENCES raw.trips (trip_id)'
    ];
BEGIN
    FOREACH c_sql IN ARRAY constraints LOOP
        BEGIN
            EXECUTE c_sql;
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END;
    END LOOP;
END;
$$;

-- Attach auto-ingestion_seq + immutability triggers to all 6 event-history tables
DO $$
DECLARE
    t TEXT;
    history_tables TEXT[] := ARRAY[
        'booking_event_history',
        'passenger_event_history',
        'seat_allocation_history',
        'payment_event_history',
        'refund_event_history',
        'trip_event_history'
    ];
BEGIN
    FOREACH t IN ARRAY history_tables LOOP
        EXECUTE format(
            'DROP TRIGGER IF EXISTS trg_%I_seq ON raw.%I; '
            'CREATE TRIGGER trg_%I_seq BEFORE INSERT ON raw.%I '
            'FOR EACH ROW EXECUTE FUNCTION raw.assign_event_ingestion_seq();',
            t, t, t, t
        );
        EXECUTE format(
            'DROP TRIGGER IF EXISTS trg_%I_immutable ON raw.%I; '
            'CREATE TRIGGER trg_%I_immutable BEFORE UPDATE OR DELETE ON raw.%I '
            'FOR EACH ROW EXECUTE FUNCTION raw.prevent_event_history_mutation();',
            t, t, t, t
        );
    END LOOP;
END;
$$;

-- Attach updated_at triggers to mutable current-state tables
DO $$
DECLARE
    t TEXT;
    mutable_tables TEXT[] := ARRAY[
        'users', 'passengers', 'cities', 'stops', 'operators', 'routes',
        'buses', 'trips', 'trip_seats', 'seat_holds', 'bookings',
        'booking_passengers', 'booking_seats', 'ticket_documents',
        'refund_policies', 'payment_transactions', 'payment_attempts',
        'refund_requests', 'refund_transactions', 'notifications'
    ];
BEGIN
    FOREACH t IN ARRAY mutable_tables LOOP
        EXECUTE format(
            'DROP TRIGGER IF EXISTS trg_%I_updated_at ON raw.%I; '
            'CREATE TRIGGER trg_%I_updated_at BEFORE UPDATE ON raw.%I '
            'FOR EACH ROW EXECUTE FUNCTION raw.set_updated_at();',
            t, t, t, t
        );
    END LOOP;
END;
$$;
