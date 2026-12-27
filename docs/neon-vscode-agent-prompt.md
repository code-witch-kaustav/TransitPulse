# Optional Neon MCP Workflow (VS Code Chat / Codex)

Neon MCP is an **optional development-time convenience** and is **never** a runtime dependency of FastAPI, React, Agentic-AI, or Databricks.

## Safe Step-by-Step Workflow

1. **Verify target environment (read-only):**
   - Call `list_organizations` and `list_projects` to confirm you are pointing at `bus-booking-platform` and database `bus_booking_db`.
   - Inspect existing schemas/tables with `get_database_tables` / `describe_table_schema`.
2. **Review local DDL & seed CSVs first:**
   - Inspect `Bus-DE/data_project_setup/ddl/01..04_*.sql` and explain relationships, PK/FK constraints, partial unique indexes, and `event_ingestion_counters`.
3. **Ask for explicit approval** before running any DDL write, bulk seed load, update, delete, drop, truncate, or reset on any database with existing data.
4. **Apply DDL in order** (`01` → `02` → `03` → `04`) using `run_sql` / `run_sql_transaction` (or fall back to `uv run python -m data_project_setup.setup_neon` inside `Bus-DE/`).
5. **Load seed data:**
   - Neon MCP SQL tools cannot upload local CSV files directly. Use `uv run python -m data_project_setup.load_data --validate-only` and then `uv run python -m data_project_setup.load_data` (or paste generated INSERT batches in the Neon SQL Editor).
6. **Verify:**
   - Run `uv run python -m data_project_setup.verify_data` and read-only SQL count/join checks via MCP (`SELECT count(*) ...`).
7. **Safety rule:** Never drop/truncate project tables without explicit owner confirmation.
