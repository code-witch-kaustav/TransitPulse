# Agentic-AI — Domain-Specific Bus Booking Assistant

LangGraph + Groq conversational assistant restricted exclusively to YatraBus booking tasks. Calls approved FastAPI tools only — zero direct database, SQL, or MCP access.

## Run locally (Python 3.12 + uv)

```powershell
cd Agentic-AI
uv sync --python 3.12 --extra dev
uv run uvicorn app.main:app --reload --port 8001
```

If `GROQ_API_KEY` is not set, the service runs in graceful deterministic fallback mode using the exact same LangGraph graph, guardrails, confirmation gates, and approved FastAPI tools.
