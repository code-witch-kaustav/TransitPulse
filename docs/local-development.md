# Local Development Guide (Single Root `.venv`, 8 GB RAM Friendly)

All Python services (`FastAPI`, `Agentic-AI`, `Bus-DE` data setup, `dbt`, and `Dagster`) share **one unified `.venv`** at the repository root (`uv sync --python 3.12 --extra dev`).

| Service | Port | Command (from repository root) |
|---|---|---|
| FastAPI backend | `8000` | `uv run --no-sync uvicorn app.main:app --app-dir FastAPI --reload --port 8000` |
| Agentic-AI (LangGraph + Groq) | `8001` | `uv run --no-sync uvicorn app.main:app --app-dir Agentic-AI --reload --port 8001` |
| YatraBus Passenger UI | `5173` | `cd UI\Bus-Booking-UI && npm run dev` |
| BusPay Merchant UI | `5174` | `cd UI\BusPay-UI && npm run dev` |
| Dagster UI | `3000` | `cd Bus-DE && ..\.venv\Scripts\dagster.exe dev -w dagster\workspace.yaml` |

## Why `docker-compose.yml` Exists (Optional)
Docker is **not required** for this project. `docker-compose.yml` is provided purely as an optional lightweight wrapper for `FastAPI` and `Agentic-AI` because the master specification requested one. With Neon hosted in the cloud and Databricks Serverless running ETL, local `uv run` + `npm run dev` is recommended on 8 GB RAM machines.

## Groq Models Note
- `GROQ_MODEL` must be a **chat/generation model** (e.g., `qwen/qwen3.8-27b` or `openai/gpt-oss-20b`).
- `GROQ_GUARD_MODEL` (`meta-llama/llama-prompt-guard-2-22m`) is a **prompt-injection classifier**, wired as a secondary guardrail layer in `Agentic-AI/app/guardrails/safety.py`.

## Token Rotation Reminder
Rotate any Databricks PAT or Groq API key pasted in chat after completing setup, and update local untracked `.env` only.
