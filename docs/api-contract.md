# API Contract Summary (`/api/v1`)

Full interactive OpenAPI spec is served live at `http://localhost:8000/docs`.

| Group | Endpoints | Auth |
|---|---|---|
| Health | `GET /health`, `GET /ready` | Public |
| Auth | `POST /auth/register`, `/auth/login`, `/auth/refresh`, `/auth/logout`; `GET/PUT /auth/me`; `/auth/saved-passengers` | Public / User |
| Catalog | `GET /cities`, `/stops`, `/operators`, `/routes`, `/buses`, `/trips`, `/trips/{trip_id}` | Public |
| Seats & Holds | `GET /trips/{trip_id}/seats`; `POST /seat-holds`; `DELETE /seat-holds/{hold_id}` | Optional / User |
| Bookings | `POST /bookings`, `GET /bookings`, `GET /bookings/{id_or_ref}`, `POST /bookings/{id}/cancel`, `POST /bookings/{id}/reactivate` | Owner / Admin |
| Ticket Docs | `GET /bookings/{id}/documents/pdf`, `/documents/ticket-cards.zip`; `GET /tickets/{ticket_id}`, `/card.png`, `/card.jpg`; `GET /tickets/validate?token=...` | Owner / Merchant (QR public) |
| BusPay Simulator | `POST /payments/create`, `GET /payments/{id}`, `POST /payments/{id}/simulate`, `POST /webhooks/payment` | Owner / HMAC |
| Refunds | `GET /cancellations/eligibility`, `POST /refunds/requests`, `GET /refunds/requests` | Owner |
| Merchant | `GET /merchant/metrics`, `/transactions`, `/refunds`, `/webhooks`; `POST /merchant/refunds/{id}/decision` | Merchant / Admin |
| Notifications | `GET /notifications`, `POST /notifications/{id}/read` | User |
| AI Assistant (`:8001`) | `GET /health`, `POST /api/v1/chat` | Optional Bearer JWT |
