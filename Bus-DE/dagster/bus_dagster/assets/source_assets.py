"""Source metadata asset representing Neon PostgreSQL (no local extraction runs here)."""

from dagster import asset


@asset(
    group_name="bus_booking_source",
    description="Tracks Neon operational source metadata (`bus_booking_db.raw`); extraction runs in Databricks Spark JDBC.",
)
def neon_source_registry() -> dict[str, object]:
    return {
        "database": "bus_booking_db",
        "schema": "raw",
        "current_state_tables": 16,
        "event_history_tables": 6,
        "cursor_strategy": "updated_at+overlap (mutable) and transaction-safe ingestion_seq (event history)",
    }
