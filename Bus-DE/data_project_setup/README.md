# Neon Source Setup (`Bus-DE/data_project_setup`)

Manages DDL, deterministic synthetic seed CSVs, loading, and verification for `bus_booking_db.raw`.

> **Design rule:** No `scripts/` directory is used here. Operational changes (bookings, payments, cancellations, refunds, event transitions) are created through the real FastAPI backend.

## Commands (run from `Bus-DE/`)

```powershell
uv sync --python 3.12
uv run python -m data_project_setup.setup_neon
uv run python -m data_project_setup.load_data --validate-only
uv run python -m data_project_setup.load_data
uv run python -m data_project_setup.verify_data
```

Requires `NEON_DATABASE_URL` or `DATABASE_URL` pointing to `bus_booking_db` in root `.env`.
