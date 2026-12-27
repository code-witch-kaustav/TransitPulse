-- ============================================================================
-- Bus Booking Platform — Neon PostgreSQL DDL (Step 02)
-- Creates all normalized current-state tables, ingestion counters,
-- and append-only event-history tables in `bus_booking_db.raw`.
-- Note: Foreign keys, CHECK constraints, unique constraints, triggers,
-- and indexes are applied in 03_create_constraints.sql and 04_create_indexes.sql.
-- ============================================================================

-- 1. Identity & Passenger
CREATE TABLE IF NOT EXISTS raw.users (
    user_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email           TEXT NOT NULL,
    full_name       TEXT NOT NULL,
    phone           TEXT,
    password_hash   TEXT NOT NULL,
    role            TEXT NOT NULL DEFAULT 'passenger',
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.passengers (
    passenger_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    owner_user_id        UUID,
    full_name            TEXT NOT NULL,
    age                  SMALLINT NOT NULL,
    gender               TEXT,
    phone                TEXT,
    email                TEXT,
    id_type              TEXT,
    id_reference_masked  TEXT,
    is_saved_profile     BOOLEAN NOT NULL DEFAULT FALSE,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 2. Geography, Operators & Schedules
CREATE TABLE IF NOT EXISTS raw.cities (
    city_id      TEXT PRIMARY KEY,
    city_name    TEXT NOT NULL,
    state        TEXT NOT NULL DEFAULT 'West Bengal',
    is_hub       BOOLEAN NOT NULL DEFAULT FALSE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.stops (
    stop_id      TEXT PRIMARY KEY,
    city_id      TEXT NOT NULL,
    stop_name    TEXT NOT NULL,
    landmark     TEXT,
    stop_type    TEXT NOT NULL DEFAULT 'BOTH',
    latitude     NUMERIC(9,6),
    longitude    NUMERIC(9,6),
    is_active    BOOLEAN NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.operators (
    operator_id     TEXT PRIMARY KEY,
    operator_code   TEXT NOT NULL,
    operator_name   TEXT NOT NULL,
    contact_email   TEXT,
    contact_phone   TEXT,
    rating          NUMERIC(2,1) NOT NULL DEFAULT 4.2,
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.routes (
    route_id                    TEXT PRIMARY KEY,
    route_code                  TEXT NOT NULL,
    source_city_id              TEXT NOT NULL,
    destination_city_id         TEXT NOT NULL,
    source_stop_id              TEXT NOT NULL,
    destination_stop_id         TEXT NOT NULL,
    distance_km                 NUMERIC(6,2) NOT NULL,
    estimated_duration_minutes  INTEGER NOT NULL,
    is_active                   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.buses (
    bus_id            TEXT PRIMARY KEY,
    operator_id       TEXT NOT NULL,
    registration_ref  TEXT NOT NULL,
    bus_name          TEXT NOT NULL,
    bus_type          TEXT NOT NULL,
    layout_template   TEXT NOT NULL,
    total_seats       INTEGER NOT NULL,
    has_upper_deck    BOOLEAN NOT NULL DEFAULT FALSE,
    amenities         JSONB NOT NULL DEFAULT '[]'::jsonb,
    is_active         BOOLEAN NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.trips (
    trip_id          TEXT PRIMARY KEY,
    route_id         TEXT NOT NULL,
    bus_id           TEXT NOT NULL,
    operator_id      TEXT NOT NULL,
    journey_date     DATE NOT NULL,
    departure_time   TIMESTAMPTZ NOT NULL,
    arrival_time     TIMESTAMPTZ NOT NULL,
    base_fare        NUMERIC(10,2) NOT NULL,
    currency         CHAR(3) NOT NULL DEFAULT 'INR',
    trip_status      TEXT NOT NULL DEFAULT 'SCHEDULED',
    boarding_points  JSONB NOT NULL DEFAULT '[]'::jsonb,
    dropping_points  JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.trip_seats (
    trip_seat_id        TEXT PRIMARY KEY,
    trip_id             TEXT NOT NULL,
    seat_label          TEXT NOT NULL,
    seat_type           TEXT NOT NULL,
    deck                TEXT NOT NULL DEFAULT 'LOWER',
    row_num             SMALLINT NOT NULL,
    col_num             SMALLINT NOT NULL,
    is_window           BOOLEAN NOT NULL DEFAULT FALSE,
    is_aisle            BOOLEAN NOT NULL DEFAULT FALSE,
    is_ladies_reserved  BOOLEAN NOT NULL DEFAULT FALSE,
    fare_amount         NUMERIC(10,2) NOT NULL,
    currency            CHAR(3) NOT NULL DEFAULT 'INR',
    seat_status         TEXT NOT NULL DEFAULT 'AVAILABLE',
    held_by_hold_id     UUID,
    held_by_user_id     UUID,
    hold_expires_at     TIMESTAMPTZ,
    version             INTEGER NOT NULL DEFAULT 1,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 3. Seat Holds, Bookings, Passengers & Tickets
CREATE TABLE IF NOT EXISTS raw.seat_holds (
    hold_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trip_id          TEXT NOT NULL,
    user_id          UUID NOT NULL,
    seat_ids         JSONB NOT NULL,
    status           TEXT NOT NULL DEFAULT 'ACTIVE',
    idempotency_key  TEXT,
    expires_at       TIMESTAMPTZ NOT NULL,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.bookings (
    booking_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_reference   TEXT NOT NULL,
    user_id             UUID NOT NULL,
    trip_id             TEXT NOT NULL,
    boarding_stop_id    TEXT,
    dropping_stop_id    TEXT,
    boarding_point_name TEXT,
    dropping_point_name TEXT,
    hold_id             UUID,
    booking_status      TEXT NOT NULL DEFAULT 'PENDING_PAYMENT',
    passenger_count     SMALLINT NOT NULL,
    gross_amount        NUMERIC(10,2) NOT NULL,
    discount_amount     NUMERIC(10,2) NOT NULL DEFAULT 0,
    net_amount          NUMERIC(10,2) NOT NULL,
    refunded_amount     NUMERIC(10,2) NOT NULL DEFAULT 0,
    currency            CHAR(3) NOT NULL DEFAULT 'INR',
    idempotency_key     TEXT,
    contact_email       TEXT NOT NULL,
    contact_phone       TEXT,
    notes               TEXT,
    confirmed_at        TIMESTAMPTZ,
    cancelled_at        TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.booking_passengers (
    booking_passenger_id  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id            UUID NOT NULL,
    ticket_id             TEXT NOT NULL,
    passenger_profile_id  UUID,
    trip_seat_id          TEXT NOT NULL,
    seat_label            TEXT NOT NULL,
    passenger_name        TEXT NOT NULL,
    passenger_age         SMALLINT NOT NULL,
    passenger_gender      TEXT,
    contact_phone         TEXT,
    fare_amount           NUMERIC(10,2) NOT NULL,
    currency              CHAR(3) NOT NULL DEFAULT 'INR',
    passenger_status      TEXT NOT NULL DEFAULT 'PENDING_PAYMENT',
    qr_token_hash         TEXT,
    qr_token_nonce        TEXT,
    cancelled_at          TIMESTAMPTZ,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.booking_seats (
    booking_seat_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id            UUID NOT NULL,
    booking_passenger_id  UUID NOT NULL,
    trip_id               TEXT NOT NULL,
    trip_seat_id          TEXT NOT NULL,
    seat_label            TEXT NOT NULL,
    allocation_status     TEXT NOT NULL DEFAULT 'HELD',
    is_active             BOOLEAN NOT NULL DEFAULT TRUE,
    allocated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    released_at           TIMESTAMPTZ,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.ticket_documents (
    document_id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id            UUID NOT NULL,
    booking_passenger_id  UUID,
    document_type         TEXT NOT NULL,
    document_version      INTEGER NOT NULL DEFAULT 1,
    storage_key           TEXT NOT NULL,
    content_hash          TEXT NOT NULL,
    status                TEXT NOT NULL DEFAULT 'ACTIVE',
    generated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 4. Policy, BusPay Simulator Payments & Refunds
CREATE TABLE IF NOT EXISTS raw.refund_policies (
    policy_id                   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    policy_code                 TEXT NOT NULL,
    policy_name                 TEXT NOT NULL,
    min_hours_before_departure  NUMERIC(6,2) NOT NULL,
    max_hours_before_departure  NUMERIC(6,2),
    refund_percent              NUMERIC(5,2) NOT NULL,
    is_provisional              BOOLEAN NOT NULL DEFAULT TRUE,
    is_active                   BOOLEAN NOT NULL DEFAULT TRUE,
    effective_from              TIMESTAMPTZ NOT NULL DEFAULT now(),
    effective_to                TIMESTAMPTZ,
    notes                       TEXT,
    created_at                  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.payment_transactions (
    payment_transaction_id  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    payment_reference       TEXT NOT NULL,
    booking_id              UUID NOT NULL,
    user_id                 UUID NOT NULL,
    amount                  NUMERIC(10,2) NOT NULL,
    refunded_amount         NUMERIC(10,2) NOT NULL DEFAULT 0,
    currency                CHAR(3) NOT NULL DEFAULT 'INR',
    payment_method          TEXT,
    payment_status          TEXT NOT NULL DEFAULT 'CREATED',
    simulator_provider      TEXT NOT NULL DEFAULT 'BUSPAY_TEST_SIMULATOR',
    idempotency_key         TEXT,
    checkout_expires_at     TIMESTAMPTZ NOT NULL,
    paid_at                 TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.payment_attempts (
    payment_attempt_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    payment_transaction_id  UUID NOT NULL,
    attempt_number          INTEGER NOT NULL,
    payment_method          TEXT NOT NULL,
    test_instrument_ref     TEXT,
    simulated_scenario      TEXT NOT NULL,
    attempt_status          TEXT NOT NULL DEFAULT 'INITIATED',
    gateway_response_code   TEXT,
    gateway_message         TEXT,
    idempotency_key         TEXT,
    attempted_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at            TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.refund_requests (
    refund_request_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    refund_reference          TEXT NOT NULL,
    booking_id                UUID NOT NULL,
    booking_passenger_id      UUID,
    payment_transaction_id    UUID NOT NULL,
    requested_by_user_id      UUID NOT NULL,
    policy_id                 UUID,
    requested_amount          NUMERIC(10,2) NOT NULL,
    eligible_amount           NUMERIC(10,2) NOT NULL,
    currency                  CHAR(3) NOT NULL DEFAULT 'INR',
    refund_percent_applied    NUMERIC(5,2) NOT NULL,
    policy_explanation        TEXT NOT NULL,
    reason                    TEXT NOT NULL,
    refund_status             TEXT NOT NULL DEFAULT 'PENDING_APPROVAL',
    reviewed_by_user_id       UUID,
    merchant_decision_reason  TEXT,
    idempotency_key           TEXT,
    requested_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    reviewed_at               TIMESTAMPTZ,
    created_at                TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.refund_transactions (
    refund_transaction_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    refund_request_id       UUID NOT NULL,
    payment_transaction_id  UUID NOT NULL,
    booking_id              UUID NOT NULL,
    simulator_refund_ref    TEXT NOT NULL,
    amount                  NUMERIC(10,2) NOT NULL,
    currency                CHAR(3) NOT NULL DEFAULT 'INR',
    refund_tx_status        TEXT NOT NULL DEFAULT 'PROCESSING',
    gateway_message         TEXT,
    processed_at            TIMESTAMPTZ,
    idempotency_key         TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 5. Notifications, Webhooks & Transactional Outbox
CREATE TABLE IF NOT EXISTS raw.notifications (
    notification_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id              UUID NOT NULL,
    audience_role        TEXT NOT NULL,
    notification_type    TEXT NOT NULL,
    title                TEXT NOT NULL,
    message              TEXT NOT NULL,
    related_entity_type  TEXT,
    related_entity_id    TEXT,
    is_read              BOOLEAN NOT NULL DEFAULT FALSE,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.webhook_delivery_logs (
    webhook_log_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key         TEXT NOT NULL,
    event_type              TEXT NOT NULL,
    payment_transaction_id  UUID,
    signature_valid         BOOLEAN NOT NULL,
    processing_status       TEXT NOT NULL,
    http_status             INTEGER NOT NULL,
    payload_json            JSONB NOT NULL,
    error_message           TEXT,
    received_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
    processed_at            TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS raw.outbox_events (
    outbox_event_id  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    aggregate_type   TEXT NOT NULL,
    aggregate_id     TEXT NOT NULL,
    event_type       TEXT NOT NULL,
    payload_json     JSONB NOT NULL,
    idempotency_key  TEXT,
    status           TEXT NOT NULL DEFAULT 'PENDING',
    attempt_count    INTEGER NOT NULL DEFAULT 0,
    last_error       TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at     TIMESTAMPTZ
);

-- 6. Transaction-safe commit-ordered ingestion sequence counters
CREATE TABLE IF NOT EXISTS raw.event_ingestion_counters (
    stream_name  TEXT PRIMARY KEY,
    last_seq     BIGINT NOT NULL DEFAULT 0,
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 7. Append-only Event-History Tables (immutable via trigger in Step 03)
CREATE TABLE IF NOT EXISTS raw.booking_event_history (
    event_id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ingestion_seq      BIGINT NOT NULL,
    booking_id         UUID NOT NULL,
    booking_reference  TEXT NOT NULL,
    event_type         TEXT NOT NULL,
    previous_status    TEXT,
    new_status         TEXT NOT NULL,
    event_timestamp    TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_type         TEXT NOT NULL,
    actor_id           TEXT,
    reason             TEXT,
    metadata_json      JSONB NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key    TEXT,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.passenger_event_history (
    event_id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ingestion_seq         BIGINT NOT NULL,
    booking_passenger_id  UUID NOT NULL,
    booking_id            UUID NOT NULL,
    ticket_id             TEXT NOT NULL,
    event_type            TEXT NOT NULL,
    previous_status       TEXT,
    new_status            TEXT NOT NULL,
    event_timestamp       TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_type            TEXT NOT NULL,
    actor_id              TEXT,
    reason                TEXT,
    metadata_json         JSONB NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key       TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.seat_allocation_history (
    event_id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ingestion_seq         BIGINT NOT NULL,
    trip_id               TEXT NOT NULL,
    trip_seat_id          TEXT NOT NULL,
    booking_id            UUID,
    booking_passenger_id  UUID,
    event_type            TEXT NOT NULL,
    previous_status       TEXT,
    new_status            TEXT NOT NULL,
    event_timestamp       TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_type            TEXT NOT NULL,
    actor_id              TEXT,
    reason                TEXT,
    metadata_json         JSONB NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key       TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.payment_event_history (
    event_id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ingestion_seq           BIGINT NOT NULL,
    payment_transaction_id  UUID NOT NULL,
    booking_id              UUID NOT NULL,
    event_type              TEXT NOT NULL,
    previous_status         TEXT,
    new_status              TEXT NOT NULL,
    amount                  NUMERIC(10,2),
    currency                CHAR(3) NOT NULL DEFAULT 'INR',
    event_timestamp         TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_type              TEXT NOT NULL,
    actor_id                TEXT,
    reason                  TEXT,
    metadata_json           JSONB NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key         TEXT,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.refund_event_history (
    event_id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ingestion_seq         BIGINT NOT NULL,
    refund_request_id     UUID NOT NULL,
    booking_id            UUID NOT NULL,
    booking_passenger_id  UUID,
    event_type            TEXT NOT NULL,
    previous_status       TEXT,
    new_status            TEXT NOT NULL,
    amount                NUMERIC(10,2),
    currency              CHAR(3) NOT NULL DEFAULT 'INR',
    event_timestamp       TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_type            TEXT NOT NULL,
    actor_id              TEXT,
    reason                TEXT,
    metadata_json         JSONB NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key       TEXT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw.trip_event_history (
    event_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    ingestion_seq    BIGINT NOT NULL,
    trip_id          TEXT NOT NULL,
    event_type       TEXT NOT NULL,
    previous_status  TEXT,
    new_status       TEXT NOT NULL,
    event_timestamp  TIMESTAMPTZ NOT NULL DEFAULT now(),
    actor_type       TEXT NOT NULL,
    actor_id         TEXT,
    reason           TEXT,
    metadata_json    JSONB NOT NULL DEFAULT '{}'::jsonb,
    idempotency_key  TEXT,
    created_at       TIMESTAMPTZ NOT NULL DEFAULT now()
);
