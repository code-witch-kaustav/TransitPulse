# Databricks Lakehouse Assets (`Bus-DE/databricks`)

- `00_setup/01_create_catalog_and_schemas.ipynb` — Creates `bus_booking` catalog, `raw`, `bronze`, `quarantine`, `silver`, `gold` schemas, and `/Volumes/bus_booking/raw/landing_files/`.
- `00_setup/02_extract_neon_to_volume_incremental.ipynb` — Query-based Spark JDBC incremental extractor (Pipeline A `updated_at` + overlap; Pipeline B commit-ordered `ingestion_seq`).
- `02_sql_query_test/verify_layers.sql` — SQL checks verifying physical Bronze tables, exact schema names, and `CONFIRMED -> CANCELLED -> CONFIRMED` preservation.
- `03_pyspark_query_test/verify_volume_batches.py` — Checks landed CSV folders and `_checkpoints/` JSON files.
- `04_idempotency_check/verify_idempotency.sql` — Checks duplicate deliveries, event ID uniqueness, and ingestion_seq uniqueness.

No DABs (Databricks Asset Bundles) and no CDC / logical replication slots are used.
