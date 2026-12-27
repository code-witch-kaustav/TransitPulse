<div align="center">
  <h1>TransitPulse — Bus Booking Platform &amp; Data Engineering</h1>
  <img src="assets/TransitPulse_Banner.svg" alt="TransitPulse banner" width="100%">
  <br>
  <p>
    <strong>Integrated West Bengal bus booking platform with BusPay test payment simulator, LangGraph AI assistant, and end-to-end Neon → Databricks → dbt → Dagster analytics.</strong>
  </p>
</div>

## Architecture

<p align="center">
  <img src="assets/TransitPulse_Architecture.svg" alt="TransitPulse end-to-end architecture" width="100%">
</p>

## Dagster Asset Lineage

This is the live Dagster UI asset lineage captured from `bus_dagster.definitions` (`http://127.0.0.1:3000/asset-groups` — **74 materializable assets** across 3 asset groups, plus 22 `landing_files/*` logical source specs = 96 asset keys). You can also open the clean vector overview in [assets/Dagster.svg](assets/Dagster.svg) (or click **Download as SVG** inside Dagster UI to export the raw `<foreignObject>` SVG directly).

<p align="center">
  <img src="assets/Dagster_Lineage.png" alt="Live Dagster UI asset lineage graph for TransitPulse" width="100%">
</p>

<p align="center">
  <img src="assets/Dagster.svg" alt="TransitPulse Dagster end-to-end architecture lineage vector diagram" width="100%">
</p>

Dagster orchestrates `neon_source_registry → raw_volume_landing_batch` (Databricks Spark JDBC Job `469073717095438`, strictly polling `TERMINATED`/`SKIPPED`/`INTERNAL_ERROR` until `result_state == "SUCCESS"` so `dbt` never runs in parallel or on top of a failed extraction) → `landing_files/*` (22 logical Volume source specs) → `bus_bronze_assets` (`br_*` physical Delta `read_files()`) → `bus_quarantine_assets` (`quarantine_*`) / `bus_silver_assets` (`stg_*`) → `bus_snapshot_assets` (`snap_*`) → `bus_gold_assets` (`dim_*`, `fact_*`, `obt_booking_analytics`, `agg_*`).

An integrated multi-operator West Bengal bus reservation platform (Kolkata primary hub) featuring:
- **YatraBus Passenger UI** (`UI/Bus-Booking-UI`) — React + TypeScript + Vite + Tailwind CSS v4 (designed with Stitch `DESIGN.md` tokens)
- **BusPay Merchant Dashboard** (`UI/BusPay-UI`) — separate operational dashboard for simulated payments, refund approvals, and webhook logs
- **FastAPI Backend** (`FastAPI/`) — authoritative operational API, seat locking, PDF/PNG/JPEG/ZIP tickets, opaque QR validation, BusPay test simulator, and provisional refund policy engine
- **AI Bus Booking Assistant** (`Agentic-AI/`) — domain-restricted LangGraph + Groq assistant calling approved FastAPI tools only (zero direct DB access)
- **Neon PostgreSQL Source of Truth** (`bus_booking_db.raw`) — normalized current-state tables + 6 immutable append-only event-history streams + transaction-safe `ingestion_seq` counters
- **Databricks + dbt Core + Dagster** (`Bus-DE/`) — query-based Spark JDBC incremental extraction into Unity Catalog Raw Volume CSV folders, physical Delta Bronze tables via dbt `read_files()` macro, Quarantine, Silver MERGE models, SCD2 Snapshots, Gold dimensions/facts/OBT/9 aggregates, and Dagster orchestration

> **Important Notices**
> - **BusPay is strictly a TEST PAYMENT SIMULATOR.** No real money, real card numbers, CVV, bank credentials, PAN, or KYC data are ever collected or processed.
> - **Cancellation & Refund Policy defaults are PROVISIONAL** (stored in `raw.refund_policies` with `is_provisional = TRUE`) and await business-owner confirmation.
> - **Excluded by design:** Power BI, Kafka, Airflow, Databricks Asset Bundles (DABs), log-based CDC, and local/FastAPI Python JDBC extractors.

## Repository Structure

```text
Bus_Project/
├── Bus-DE/
│   ├── data_project_setup/   # Neon DDL (01..04), seed CSVs, setup/load/verify utilities (no scripts/ dir)
│   ├── databricks/           # Catalog setup + Spark JDBC extraction notebook + SQL/PySpark/idempotency tests
│   ├── dbt_bus/              # generate_schema_name, read_volume_source, sources.yml, Bronze/Quarantine/Silver/Gold/Snapshots
│   └── dagster/              # Modular Dagster assets, checks, jobs, resources, and daily schedule
├── FastAPI/                  # Authoritative backend API (Python 3.12 + uv, port 8000)
├── UI/
│   ├── Bus-Booking-UI/       # Passenger booking website (React + TS + Vite, port 5173)
│   └── BusPay-UI/            # Merchant payment dashboard (React + TS + Vite, port 5174)
├── Agentic-AI/               # LangGraph + Groq assistant (Python 3.12 + uv, port 8001)
└── docs/                     # Architecture, business rules, reuse map, research, contracts, status
```

## Quick Start (Single Root `.venv` — Python 3.12 + `uv`)

```powershell
# 1. Install ONE unified Python 3.12 virtualenv at the repo root
uv sync --python 3.12 --extra dev
Copy-Item .env.example .env  # never commit .env

# 2. Neon DDL, seed validation, idempotent load, and verification (from Bus-DE/)
cd Bus-DE
..\.venv\Scripts\python.exe -m data_project_setup.setup_neon
..\.venv\Scripts\python.exe -m data_project_setup.load_data --validate-only
..\.venv\Scripts\python.exe -m data_project_setup.load_data
..\.venv\Scripts\python.exe -m data_project_setup.verify_data
cd ..

# 3. FastAPI backend (:8000) & Agentic-AI assistant (:8001)
uv run --no-sync uvicorn app.main:app --app-dir FastAPI --reload --port 8000
uv run --no-sync uvicorn app.main:app --app-dir Agentic-AI --reload --port 8001

# 4. Passenger UI (:5173) and BusPay Merchant UI (:5174)
cd UI\Bus-Booking-UI && npm install && npm run dev
cd UI\BusPay-UI && npm install && npm run dev
```

*(Note: `docker-compose.yml` is completely optional and not required — running locally via `uv` + `npm` is lighter and recommended for 8 GB RAM laptops.)*

## Tests & Validation

```powershell
# FastAPI unit + live Neon integration tests (includes CONFIRMED -> CANCELLED -> CONFIRMED invariant)
cd FastAPI && uv run --no-sync pytest -v

# Agentic-AI guardrail & LangGraph tests
cd Agentic-AI && uv run --no-sync pytest -v

# dbt parse/compile (from Bus-DE/dbt_bus)
..\.venv\Scripts\dbt.exe parse --profiles-dir . --project-dir .

# Dagster UI (from Bus-DE/)
uv run dagster dev -w dagster/workspace.yaml

# React UI builds
cd UI\Bus-Booking-UI && npm run build
cd UI\BusPay-UI && npm run build
```

## Documentation

- [Architecture](docs/architecture.md)
- [Business Rules & Provisional Policy](docs/business-rules.md)
- [Database Design](docs/database-design.md)
- [Data Dictionary](docs/data-dictionary.md)
- [API Contract](docs/api-contract.md)
- [Local Development](docs/local-development.md)
- [Security](docs/security.md)
- [Optional Neon MCP Workflow](docs/neon-vscode-agent-prompt.md)
- [FoodOrder Reuse Map](docs/foodorder-reuse-map.md)
- [UI Reference Research](docs/reference-research.md)
- [Implementation Status](docs/IMPLEMENTATION_STATUS.md)

## Stitch UI Project

- Designs generated with Google Stitch MCP: `projects/5660820996480982278` (`DESIGN.md` + 5 desktop screens).
