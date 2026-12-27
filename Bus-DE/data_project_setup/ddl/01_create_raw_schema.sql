-- ============================================================================
-- Bus Booking Platform — Neon PostgreSQL DDL (Step 01)
-- Target database: bus_booking_db
-- All operational, history, and ingestion-control tables live in schema `raw`.
-- Keep `public` unused.
-- ============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE SCHEMA IF NOT EXISTS raw;

COMMENT ON SCHEMA raw IS
    'Operational source schema for Bus Booking Platform (bus_booking_db.raw). '
    'Contains current-state tables, append-only event history, outbox, and '
    'transaction-safe ingestion_seq counters.';
