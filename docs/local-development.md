# Local Development Guide (8 GB RAM Friendly)

| Service | Port | Command |
|---|---|---|
| FastAPI backend | `8000` | `cd FastAPI && uv run --no-sync uvicorn app.main:app --reload --port 8000` |
| Agentic-AI (LangGraph + Groq) | `8001` | `cd Agentic-AI && uv run --no-sync uvicorn app.main:app --reload --port 8001` |
| YatraBus Passenger UI | `5173` | `cd UI/Bus-Booking-UI && npm run dev` |
| BusPay Merchant UI | `5174` | `cd UI/BusPay-UI && npm run dev` |
| Dagster UI | `3000` | `cd Bus-DE && uv run dagster dev -w dagster/workspace.yaml` |

## Required Manual Cloud Setup Steps
1. **Groq API key (optional):** Set `GROQ_API_KEY` in root `.env` to switch `Agentic-AI` from graceful deterministic fallback to live Groq LLM phrasing.
2. **Databricks Free Edition:**
   - Run `Bus-DE/databricks/00_setup/01_create_catalog_and_schemas.ipynb` once to create `bus_booking` catalog, schemas (`raw`, `bronze`, `quarantine`, `silver`, `gold`), and `/Volumes/bus_booking/raw/landing_files/`.
   - Create read-only Neon role `bus_jdbc_reader` and store `neon_jdbc_url`, `neon_username`, `neon_password` in Databricks secret scope `bus_booking`.
   - Upload and run `02_extract_neon_to_volume_incremental.ipynb` (with Job Max Concurrent Runs = 1), verify a tiny `LIMIT 1` JDBC connectivity test first, then run `dbt build`.
3. **Token rotation reminder:** Rotate the Databricks PAT shared in chat after setup is complete.
