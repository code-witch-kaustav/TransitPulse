# Data Dictionary

## Source (`bus_booking_db.raw`) → Lakehouse (`bus_booking`)

| Layer | Schema | Materialization | Key Purpose |
|---|---|---|---|
| Raw Landing | `/Volumes/bus_booking/raw/landing_files/` | Entity/date CSV + `_checkpoints/` | Query-based Spark JDBC extraction output |
| Bronze | `bus_booking.bronze` | Physical Delta tables (`dbt`) | `read_files()` via `read_volume_source()`; keeps `source_file` + `ingested_at` |
| Quarantine | `bus_booking.quarantine` | Physical Delta tables (`dbt`) | Invalid bookings, payments, conflicting event IDs with `reason_code` |
| Silver | `bus_booking.silver` | Incremental MERGE Delta + SCD2 Snapshots | Deduplicated conformed entities + immutable event streams |
| Gold | `bus_booking.gold` | Dims, Facts, OBT, Aggregates | Grain-documented star schema including `fact_booking_status_history` |

## Key Gold Facts & Grain
- `fact_bookings` — 1 row per parent booking (`booking_id` / `booking_reference`)
- `fact_booking_passengers` — 1 row per passenger ticket (`booking_passenger_id` / `ticket_id`)
- `fact_booking_status_history` — 1 row per immutable booking event (`event_id`, ordered by `ingestion_seq`)
- `fact_seat_allocations` — 1 row per immutable seat allocation event
- `fact_payments` — 1 row per logical BusPay simulator transaction
- `fact_payment_attempts` — 1 row per checkout attempt
- `fact_refunds` — 1 row per refund request joined with simulated execution
- `fact_refund_status_history` — 1 row per immutable refund event
- `obt_booking_analytics` — 1 row per passenger ticket enriched with booking/trip/route/operator/bus/payment
