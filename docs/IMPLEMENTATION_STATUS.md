# Implementation Status

> Updated after full phased build & automated verification.

## Environment & MCP Detection

| Tool / Server | Status | Notes / Actions Taken |
|---|---|---|
| `uv` / Python 3.12 | Available | `D:\anaconda3\Scripts\uv.exe`, `cpython-3.12.12` used for `Bus-DE`, `FastAPI`, and `Agentic-AI` virtualenvs |
| Node / npm | Available | `v24.14.0`, `npm 11.9.0`; both React UIs built cleanly |
| Databricks CLI | Available (`v1.27.0`) | Default profile `AI_DE` active (`kaustav.7rc@gmail.com`); Serverless Starter Warehouse `2da0c7e70e5e456d` |
| Neon MCP | Connected | Created fresh project `bus-booking-platform` (`patient-sea-31482196`, `aws-ap-southeast-1`, PG 17, `bus_booking_db`); applied DDL, loaded seeds idempotently, passed `verify_data.py` and full live FastAPI integration tests |
| GitHub MCP | Connected | Authenticated as `kaustavforge` (used to inspect `FoodOrder-Data-Engineering-Platform`). Note: `code-witch-kaustav` is the requested repo owner; `gh` CLI shim hit a Windows `Get-FileHash` error, so commits are saved cleanly in local `main` until account switch or remote URL is provided |
| Stitch MCP | Connected | Created project `projects/5660820996480982278` with `DESIGN.md` + 5 desktop screens (previewed inline); tokens applied to both React UIs |
| Groq API key | Not yet set | `Agentic-AI` works in graceful deterministic fallback mode with identical LangGraph graph, guardrails, and FastAPI tools |

## Phase Checklist

- [x] **Phase 0 — Repository inspection, reuse map (`docs/foodorder-reuse-map.md`), reference research (`docs/reference-research.md`), architecture & docs**
- [x] **Phase 1 — Neon schema (`bus_booking_db.raw`), commit-safe `event_ingestion_counters`, immutability triggers, deterministic seed CSVs (12 cities, 24 stops, 5 operators, 14 routes, 10 buses, 50 trips, 1,528 trip_seats, 12 passengers), setup/load/verify utilities**
- [x] **Phase 2 — FastAPI backend (auth, RBAC, catalog/search, seat map, atomic all-or-nothing holds, bookings, append-only history)**
- [x] **Phase 3 — Stitch UI designs (`DESIGN.md` + 5 screens) + Passenger React UI (`UI/Bus-Booking-UI`, builds cleanly)**
- [x] **Phase 4 — BusPay payment simulator (HMAC webhooks, idempotency) + Merchant dashboard (`UI/BusPay-UI`, builds cleanly)**
- [x] **Phase 5 — Combined PDF (ReportLab), per-passenger PNG/JPEG ticket cards (Pillow + QR), ZIP archive, opaque QR validation, provisional policy engine, passenger-level partial cancel & merchant refund approval**
- [x] **Phase 6 — Domain-specific LangGraph + Groq AI assistant (`Agentic-AI`) with prompt-injection/out-of-scope guardrails & confirmation gates**
- [x] **Phase 7 — Databricks catalog/Volume notebook + Spark JDBC incremental extraction notebook + dbt Bronze `read_files()` models (verified with `dbt parse`/`dbt compile`)**
- [x] **Phase 8 — dbt Quarantine, Silver MERGE, 3 SCD2 snapshots, Gold dims/facts/OBT/9 aggregates, `generate_schema_name.sql`, `read_volume_source.sql`, 81 data tests (0 warnings)**
- [x] **Phase 9 — Modular Dagster orchestration (`Bus-DE/dagster`), checks, jobs, daily schedule**
- [x] **Phase 10 — End-to-end documentation, secret audit, local git commits**

## Remaining Manual Cloud Steps
- *(None required for core demo!)* Optional: rotate the Databricks PAT and Groq key pasted in chat and update local untracked `.env`.

## Live Cloud Verification Results (2026-12-27)
- **GitHub (`code-witch-kaustav/TransitPulse`):** Pushed via SSH (`git@github-witch:code-witch-kaustav/TransitPulse.git`).
- **Databricks Spark JDBC (`bus_booking_neon_to_volume_extract`, Job `469073717095438`):** Run `909128274463888` `TERMINATED / SUCCESS` (225s) writing entity/date CSVs + `_checkpoints/` into `/Volumes/bus_booking/raw/landing_files/`.
- **dbt live against `bus_booking` (0 warnings, 0 errors after adding header-only CSV for empty `trip_event_history`):**
  - `bus_booking.bronze`: 22 physical Delta tables, 0 views (`44/44` audit-column tests PASS).
  - `bus_booking.quarantine`: 3 physical tables, 0 views (0 rejected rows).
  - `bus_booking.silver`: 20 incremental MERGE tables + 3 SCD2 snapshots (`PASS=47`, snapshots `PASS=3`).
  - `bus_booking.gold`: 25 physical tables (6 dims, 8 facts, 1 OBT = 3 rows, 9 aggregates + `surrogate_key_registry`, `PASS=39`).
  - **`bus_booking.gold.fact_booking_status_history`** (`BK-20261227-QCLPBF`) verified live: `NULL → PENDING_PAYMENT → CONFIRMED → PARTIALLY_CANCELLED → CANCELLED → CONFIRMED` (`ingestion_seq` 1..5, `is_reactivation_event=true` on #5).
- **Dagster (`bus_dagster.definitions`):** 96 asset keys, 81 checks, 2 jobs, 1 schedule (`02:00 IST`, `STOPPED`). Unbroken lineage verified: `neon_source_registry → raw_volume_landing_batch → landing_files/* → bronze/br_*`.
- **Visual Assets (`assets/`):** `TransitPulse_Banner.svg`, `TransitPulse_Architecture.svg`, `Dagster_combined.svg` (original Dagster UI export), and rendered `Dagster_combined.png` (96/96 green) embedded in `README.md`.
