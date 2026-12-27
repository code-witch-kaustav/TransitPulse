# Synthetic Change Batches (Optional)

In normal operation, booking transitions, payments, refunds, and seat allocations are generated through the **FastAPI** backend so all PostgreSQL transactions, row locks, idempotency checks, and append-only event history triggers run end to end.

Subdirectories are reserved for optional reproducible test fixtures:
- `booking_status_transitions/` — e.g., the mandatory `CONFIRMED -> CANCELLED -> CONFIRMED` verification scenario.
- `payment_scenarios/` — synthetic `SUCCESS`, `FAILED`, `PENDING`, `DECLINED`, `EXPIRED` payloads.
- `refund_scenarios/` — passenger-level partial cancellation and policy-window test cases.
- `seat_allocation_scenarios/` — multi-seat hold and concurrency test payloads.
