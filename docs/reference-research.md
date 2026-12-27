# Reference Research — UI & UX Patterns

Public repositories and references researched during Phase 0 for designing **YatraBus** (passenger booking UI) and **BusPay** (merchant payment dashboard). All UI code in this repository is original implementation (guided by Google Stitch designs generated via Stitch MCP); no third-party proprietary source code, logos, trademarks, or paid assets are copied.

## Bus Booking & Interactive Seat Selection References

| Repository / Reference | URL | License | Patterns Adopted |
|---|---|---|---|
| `Mathu-code/Bus-Ticket-Booking` | https://github.com/Mathu-code/Bus-Ticket-Booking | MIT | Search-filter sidebar layout, clear boarding/drop point breakdown, automated PDF ticket summary layout, confirmation page CTA hierarchy. |
| `Baljeet-Singh-Original/Bus-Booking-Project` | https://github.com/Baljeet-Singh-Original/Bus-Booking-Project | MIT | Multi-step seat selection → passenger details → payment → ticket confirmation progress flow; dynamic seat counter and fare summary strip. |
| `sivadass/online-bus-booking` | https://github.com/sivadass/online-bus-booking | Public reference (UX study only) | Clean responsive bus result cards with departure/duration/arrival visual timeline, operator badges, amenity icons, and price prominence. |

## Payment & Merchant Dashboard References

| Repository / Reference | URL | License | Patterns Adopted |
|---|---|---|---|
| `anuragpindoriya/payment-dashboard` | https://github.com/anuragpindoriya/payment-dashboard | MIT | Persistent sidebar + top filter bar shell, structured KPI card row, clean transaction status badges, form validation patterns. |
| `rafaumeu/dt-money` | https://github.com/rafaumeu/dt-money | MIT | High-contrast financial KPI summary cards (gross, net/refunded, pending), tabular numeric formatting, modal confirmation dialogs for sensitive actions. |
| `shadcndashboard/shadcndashboard` | https://github.com/shadcndashboard/shadcndashboard | MIT | Filterable/searchable operational data table design, slide-over/detail inspection panel pattern for transaction attempts and webhook logs. |

## Design Principles Applied (Original Implementation)

1. **Accessible seat state encoding:** Seat maps combine shape/iconography (solid border, dashed border, hatch/X mark, lock icon, checkmark), text labels, ARIA descriptions, AND distinct color so states never rely solely on color.
2. **Dual-deck clarity:** Sleeper/semi-sleeper buses clearly separate Lower Deck and Upper Deck with steering wheel indicator and adjacent-seat suggestion banner (never forcing adjacency).
3. **Explicit family/group UX:** Single parent **Booking ID** banner paired with per-passenger cards showing each unique **Ticket ID**, individual status badge, PNG ticket-card download, combined PDF download, and group ZIP download.
4. **Clear simulator labeling:** BusPay Checkout and BusPay Merchant UI prominently display a persistent **TEST PAYMENT SIMULATOR — NO REAL MONEY** badge and never ask for real card numbers/CVV/PAN/KYC.
5. **Domain-scoped AI drawer:** Floating assistant button opens a slide-over right panel (plus full-screen `/assistant` route) with explicit confirmation cards before any seat hold, checkout, cancellation, or refund request.
