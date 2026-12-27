# Database Design (`bus_booking_db.raw`)

One dedicated Neon PostgreSQL database (`bus_booking_db`) with schema `raw` (`public` unused).

## Core Entity Groups

- **Identity & Passenger:** `users`, `passengers`
- **Geography, Operators & Inventory:** `cities`, `stops`, `operators`, `routes`, `buses`, `trips`, `trip_seats`
- **Booking & Tickets:** `seat_holds`, `bookings` (unique `booking_reference` = Booking ID), `booking_passengers` (unique `ticket_id` = Ticket ID), `booking_seats` (partial unique index `WHERE is_active = TRUE` on `trip_seat_id`), `ticket_documents`
- **Policy, Payments & Refunds:** `refund_policies` (`is_provisional = TRUE`), `payment_transactions`, `payment_attempts`, `refund_requests`, `refund_transactions`
- **Reliability:** `notifications`, `webhook_delivery_logs`, `outbox_events`
- **Event Cursor Allocator:** `event_ingestion_counters` (`UPDATE ... RETURNING last_seq` holds row lock until commit/rollback)
- **Immutable Append-Only History (UPDATE/DELETE blocked by trigger):** `booking_event_history`, `passenger_event_history`, `seat_allocation_history`, `payment_event_history`, `refund_event_history`, `trip_event_history`
