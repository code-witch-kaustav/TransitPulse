# Bus Booking Platform — FastAPI Backend

Authoritative operational API for routes, trips, seat inventory/holds, family/group bookings, ticket documents (combined PDF, per-passenger PNG/JPEG cards, ZIP, QR validation), BusPay test payment simulator, configurable provisional refund policy, merchant operations, and notifications.

## Run locally (Python 3.12 + uv)

```powershell
cd FastAPI
uv sync --python 3.12 --extra dev
uv run uvicorn app.main:app --reload --port 8000
```

Interactive OpenAPI docs: `http://localhost:8000/docs`.

## Test

```powershell
cd FastAPI
uv run pytest -v
```
