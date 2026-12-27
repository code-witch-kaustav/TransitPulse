# Business Rules — Bus Booking Platform

## 1. Terminology & Identifiers

- **Booking ID (`booking_reference`)**: Unique public identifier for a parent family/group booking (format: `BK-YYYYMMDD-XXXXXX`, e.g., `BK-20261228-A1B2C3`). Internal DB primary key is a UUID (`booking_id`), never exposed as the primary user-facing ticket label.
- **Ticket ID (`ticket_id` / `ticket_code`)**: Unique public identifier for one individual passenger ticket within a parent booking (format: `TK-YYYYMMDD-XXXXXX-NN`, e.g., `TK-20261228-A1B2C3-01`).
- Do **not** introduce alternate reservation identifiers (like PNR) that conflict with Booking ID and Ticket ID terminology.

## 2. Provisional Cancellation & Refund Policy

> **IMPORTANT — PROVISIONAL DEFAULT (REQUIRES BUSINESS-OWNER CONFIRMATION):**
> The cancellation window and refund percentage rules below are configurable development defaults controlled by environment variables (`REFUND_*`) and stored in `raw.refund_policies` with `is_provisional = true` and effective dates. They are **not** finalized production policy.

| Window Before Trip Departure | Default Refund % | Status |
|---|---|---|
| `>= 24 hours` before departure | `90%` of passenger seat fare | Provisional default |
| `>= 6 hours` and `< 24 hours` | `50%` of passenger seat fare | Provisional default |
| `>= 2 hours` and `< 6 hours` | `25%` of passenger seat fare | Provisional default (configurable) |
| `< 2 hours` before departure | `0%` (ineligible for refund request) | Provisional default |

- Only `CONFIRMED` passenger tickets belonging to a `PAID` / `SUCCEEDED` payment can request a refund.
- FastAPI's `PolicyService` is the **sole authority** calculating eligibility and refund amount. React UI and the LangGraph AI assistant only display/explain backend results.

## 3. Family / Group Booking & Parent Status Aggregation

One parent `bookings` row groups 1 or more `booking_passengers` rows.

Parent `bookings.status` aggregation rules from passenger statuses:
- Before verified payment `SUCCESS`: `PENDING_PAYMENT` (or `EXPIRED` / `FAILED` when checkout expires or fails).
- After payment `SUCCESS`:
  - All passengers `CONFIRMED` → `CONFIRMED`
  - At least 1 passenger `CONFIRMED` and at least 1 passenger `CANCELLED` (or `CANCELLATION_PENDING`) → `PARTIALLY_CANCELLED`
  - All passengers `CANCELLED` → `CANCELLED`
- Cancellation of Passenger A **never** cancels Passenger B or C, **never** releases B/C seats, and **never** invalidates B/C Ticket IDs.
- Combined PDF reflects active/confirmed passengers and clearly labels cancelled passengers (or filters to active with a cancelled summary footer); cancelled passenger Ticket IDs always fail QR travel validation.

## 4. Seat Hold & Concurrency Rules

- Seat inventory belongs strictly to `trip_id` (`raw.trip_seats`).
- Holding multiple seats in one request is **all-or-nothing** inside a single PostgreSQL transaction using row locks (`SELECT ... FOR UPDATE`) ordered by `trip_seat_id` to prevent deadlocks.
- A partial unique index on `raw.booking_seats (trip_seat_id) WHERE is_active = TRUE` guarantees two active allocations cannot own the same trip seat.
- Hold expiry (`SEAT_HOLD_TTL_MINUTES`, default `10`) releases only `HELD` seats whose `hold_expires_at < now()` and never releases `BOOKED` / `CONFIRMED` seats.

## 5. BusPay Payment Simulator Rules

- **TEST ONLY**: No real financial gateway, no real card numbers, CVV, bank credentials, PAN, or KYC.
- Allowed synthetic outcomes: `SUCCESS`, `FAILED`, `PENDING`, `DECLINED`, `EXPIRED`.
- Only a backend-verified `SUCCESS` webhook/result (validating HMAC signature, idempotency key, exact amount, currency `INR`, and payment reference) confirms the booking and issues tickets.
- Repeated webhooks with the same `idempotency_key` return the prior result without duplicating events or double-confirming bookings.

## 6. Append-Only Event History Invariant

Every state mutation must execute in **one Neon PostgreSQL transaction**:
1. Lock and validate current state.
2. Update current-state row(s).
3. Allocate monotonically commit-ordered `ingestion_seq` via `UPDATE raw.event_ingestion_counters SET last_seq = last_seq + 1 WHERE stream_name = %s RETURNING last_seq`.
4. Insert immutable event row into the matching `*_event_history` table.
5. Insert outbox event where external notification/webhook dispatch is needed.
6. Commit atomically (or roll back all steps on failure).

Mandatory acceptance sequence for a booking entity:
`NULL -> CONFIRMED`, `CONFIRMED -> CANCELLED`, `CANCELLED -> CONFIRMED`.
All three ordered events remain permanently in `raw.booking_event_history` and in Gold `fact_booking_status_history`. Customer-facing UI does not automatically expose reactivation unless enabled by policy; controlled reactivation/test-fixture endpoint is gated and auditable.
