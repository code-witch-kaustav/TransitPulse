# Implementation Status

> Live tracker updated after every phase.

## Environment & MCP Detection

| Tool / Server | Status | Notes / Actions Taken |
|---|---|---|
| `uv` / Python 3.12 | Available | `D:\anaconda3\Scripts\uv.exe`, `cpython-3.12.12` installed |
| Node / npm | Available | `v24.14.0`, `npm 11.9.0` |
| Databricks CLI | Available (`v1.27.0`) | Default profile `AI_DE` active (`kaustav.7rc@gmail.com`); Serverless Starter Warehouse `2da0c7e70e5e456d` (STOPPED); catalogs: `workspace`, `system`, `samples`; no secret scopes yet |
| Neon MCP | Connected | Organization `AI Data Engineering` (`org-young-rain-35805496`, free plan), 0 existing projects initially |
| GitHub MCP | Connected | Authenticated as `kaustavforge` (used to inspect `FoodOrder-Data-Engineering-Platform`). Note: `code-witch-kaustav` is requested as target repo owner; `gh` CLI shim hit Windows `Get-FileHash` error — local git commits work; push destination pending user confirmation / account switch |
| Stitch MCP | Connected | Zero-install `StitchMCP` mode (`@google/stitch` CLI not globally installed; using `StitchMCP` directly) |
| Groq API key | Not yet provided | AI service built with full LangGraph + Groq integration and graceful fallback when `GROQ_API_KEY` is unset |

## Phase Checklist

- [x] **Phase 0 — Repository inspection, reuse map, reference research, docs** (in progress/completing)
- [ ] **Phase 1 — Neon schema (`bus_booking_db.raw`), event-history counters, deterministic seed CSVs, setup/load/verify utilities**
- [ ] **Phase 2 — FastAPI foundation, auth, search, seat inventory/holds, atomic bookings & event history**
- [ ] **Phase 3 — Stitch UI designs + Passenger React UI (`UI/Bus-Booking-UI`)**
- [ ] **Phase 4 — BusPay payment simulator + Merchant dashboard (`UI/BusPay-UI`)**
- [ ] **Phase 5 — Tickets (combined PDF, per-passenger PNG/JPEG card, group ZIP, QR validation), policy, cancellation, refunds, notifications**
- [ ] **Phase 6 — Domain-specific LangGraph + Groq AI assistant (`Agentic-AI`) + UI drawer/route**
- [ ] **Phase 7 — Databricks catalog/schemas/Volume + Spark JDBC incremental extraction notebook + dbt Bronze `read_files()` models**
- [ ] **Phase 8 — dbt Quarantine, Silver, snapshots, Gold dims/facts/OBT/aggregates, macros & tests**
- [ ] **Phase 9 — Dagster orchestration, checks, jobs, schedules**
- [ ] **Phase 10 — End-to-end verification, documentation polish, secret audit**

## Scope Guardrails Verified
- No Power BI, Kafka, Airflow, Databricks Asset Bundles (DABs), log-based CDC, local/FastAPI Python JDBC extractors, or real payment gateways.
- Refund policy defaults marked **provisional** pending business-owner confirmation.
