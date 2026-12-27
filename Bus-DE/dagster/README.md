# Bus Booking Dagster Orchestration (`Bus-DE/dagster`)

Coordinates the Databricks Spark JDBC extraction notebook job, Volume checkpoint verification, and ordered dbt layers (`bronze` → `quarantine` → `silver` → `snapshots` → `gold`).

## Start locally (run from `Bus-DE/`)

```powershell
uv run dagster dev -w dagster/workspace.yaml
```

No Airflow is used anywhere in this repository.
