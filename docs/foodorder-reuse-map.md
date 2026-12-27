# FoodOrder → Bus Booking Platform Reuse Map

Reference repository inspected via GitHub MCP: [`kaustavforge/FoodOrder-Data-Engineering-Platform`](https://github.com/kaustavforge/FoodOrder-Data-Engineering-Platform) (commit `32b26a422bcbbcd6c2fc1429ec6f35004144fb8d`).

> **License / provenance note:** The reference repository is owned by the user (`kaustavforge`) and contains no visible `LICENSE` file or declared license metadata. Patterns are reused strictly as the user's own starter engineering boilerplate; no unrelated third-party proprietary material, branding, banners, logos, or FoodOrder domain data is copied.

## File-by-File Mapping

| FoodOrder Source Path | Bus Booking Destination Path | Disposition | Reason |
|---|---|---|---|
| `data_project_setup/ddl/01_create_raw_schema.sql` | `Bus-DE/data_project_setup/ddl/01_create_raw_schema.sql` | `ADAPT` | Keep `CREATE SCHEMA IF NOT EXISTS raw` pattern inside `bus_booking_db`; add extension/helper notes. |
| `data_project_setup/ddl/02_create_source_tables.sql` | `Bus-DE/data_project_setup/ddl/02_create_source_tables.sql` | `REWRITE` | Replace customers/restaurants/food_items/orders with full normalized bus, trip, seat, booking, passenger, payment, refund, notification, outbox, counter, and append-only event-history tables. |
| `data_project_setup/ddl/03_create_constraints.sql` | `Bus-DE/data_project_setup/ddl/03_create_constraints.sql` | `REWRITE` | Add bus-domain FKs, `CHECK` constraints, unique Booking ID / Ticket ID, partial unique index for active trip-seat allocations, and event-history immutability constraints. |
| `data_project_setup/ddl/04_create_indexes.sql` | `Bus-DE/data_project_setup/ddl/04_create_indexes.sql` | `REWRITE` | Index `trip_id`, `journey_date`, stops, statuses, `updated_at`, history entity IDs, timestamps, and `ingestion_seq`. |
| `data_project_setup/config.py` | `Bus-DE/data_project_setup/config.py` | `ADAPT` | Reuse centralized path resolution and `load_dotenv`, update `TARGET_DATABASE_NAME` to `bus_booking_db`, support both `DATABASE_URL` and `NEON_DATABASE_URL`. |
| `data_project_setup/neon.py` | `Bus-DE/data_project_setup/neon.py` | `ADAPT` | Reuse `assert_target_database()`, `get_connection()`, `LoadStats`, and safe `psycopg.sql` parameterized batch insert pattern for bus-domain tables; omit FoodOrder customer/restaurant/order helpers. |
| `data_project_setup/setup_neon.py` | `Bus-DE/data_project_setup/setup_neon.py` | `ADAPT` | Reuse numbered DDL discovery, transactional apply, and preflight schema checks outside `raw`; update column type checks for UUID, TIMESTAMPTZ, JSONB, BIGINT, TEXT. |
| `data_project_setup/load_data.py` | `Bus-DE/data_project_setup/load_data.py` | `ADAPT` | Keep idempotent `--validate-only` + safe load CLI pattern for bus seed CSVs. |
| `data_project_setup/verify_data.py` | `Bus-DE/data_project_setup/verify_data.py` | `ADAPT` | Adapt verification checks for all bus-domain tables, FKs, seat inventories, and event-history invariants. |
| `data_project_setup/common/schemas.py` | `Bus-DE/data_project_setup/common/schemas.py` | `REWRITE` | Define bus-domain seed table schemas, load order, primary keys, and expected column types. |
| `data_project_setup/common/validation.py` | `Bus-DE/data_project_setup/common/validation.py` | `ADAPT` | Reuse CSV structural and referential-integrity validation architecture for bus CSVs. |
| `data_project_setup/scripts/` | *(not recreated)* | `EXCLUDE` | Explicitly excluded by specification to keep `Bus-DE/data_project_setup/` lean. |
| `databricks/00_setup/01_create_catalog_and_schemas.ipynb` | `Bus-DE/databricks/00_setup/01_create_catalog_and_schemas.ipynb` | `ADAPT` | Change catalog to `bus_booking`, schemas to `['raw', 'bronze', 'quarantine', 'silver', 'gold']`, keep `raw.landing_files` Volume creation. |
| `databricks/00_setup/02_create_neon_secrets.ipynb` | *(documented in README_RAW_BRONZE_INGESTION.md)* | `ADAPT` | Avoid storing token setup notebooks with editable literals; document Databricks CLI / secret scope `bus_booking` creation cleanly. |
| `databricks/00_setup/03_extract_neon_to_volume_incremental.ipynb` | `Bus-DE/databricks/00_setup/02_extract_neon_to_volume_incremental.ipynb` | `ADAPT` | Preserve Spark JDBC query-based incremental extraction into entity/date CSV folders with checkpoints and non-overwriting run filenames; extend into Pipeline A (mutable current-state using `updated_at` + overlap) and Pipeline B (append-only event history using transaction-safe `ingestion_seq`). |
| `databricks/01_cdc_setup-(optional)/` | *(excluded)* | `EXCLUDE` | Log-based CDC / logical replication is explicitly out of scope. |
| `databricks/02_sql_query_test/`, `03_pyspark_query_test/`, `04_idempotency_check/` | Same folder paths under `Bus-DE/databricks/` | `ADAPT` | Recreate focused Bus Booking SQL/PySpark verification and idempotency checks (including `CONFIRMED -> CANCELLED -> CONFIRMED`). |
| `dbt_foodorder/dbt_project.yml` | `Bus-DE/dbt_bus/dbt_project.yml` | `ADAPT` | Keep explicit `+schema` (`bronze`, `quarantine`, `silver`, `gold`), `+file_format: delta`, `+meta.dagster.group`, and layer materializations; rename project/profile to `dbt_bus`. |
| `dbt_foodorder/profiles.yml` | `Bus-DE/dbt_bus/profiles.yml` | `ADAPT` | Env-var-based Databricks profile targeting catalog `bus_booking`. |
| `dbt_foodorder/macros/generate_schema_name.sql` | `Bus-DE/dbt_bus/macros/generate_schema_name.sql` | `REUSE` | Exact custom schema-name override (also handles empty/whitespace trimmed `custom_schema_name`). |
| `dbt_foodorder/macros/safe_divide.sql` | `Bus-DE/dbt_bus/macros/safe_divide.sql` | `REUSE` | Reusable null-safe division macro. |
| `dbt_foodorder/macros/generate_surrogate_key.sql` | `Bus-DE/dbt_bus/macros/generate_surrogate_key.sql` | `ADAPT` | Adapt catalog to `bus_booking.gold.surrogate_key_registry` and add explicit single-writer/serialization documentation + merge-safe insert pattern. |
| `dbt_foodorder/macros/sync_all_surrogate_key_registries.sql` | `Bus-DE/dbt_bus/macros/sync_all_surrogate_key_registries.sql` | `ADAPT` | Sync surrogate keys for bus dimensions (`dim_route`, `dim_operator`, `dim_bus`, `dim_trip`, `dim_passenger`, `dim_date`). |
| `dbt_foodorder/models/sources/sources.yml` | `Bus-DE/dbt_bus/models/sources/sources.yml` | `REWRITE` | Logical metadata-only `landing_files` registry with `meta.volume_path` and `meta.file_format` for `read_volume_source()` (NOT physical table relations). |
| `dbt_foodorder/models/bronze/*` | `Bus-DE/dbt_bus/models/bronze/br_*.sql` | `REWRITE` | Physical Delta tables materialized via `read_volume_source()` (`read_files()`), with `source_file` and `ingested_at` audit columns and `-- depends_on: {{ source(...) }}`. |
| `dbt_foodorder/models/quarantine/*`, `silver/*`, `gold/*`, `snapshots/*`, `tests/*` | `Bus-DE/dbt_bus/...` | `REWRITE` | Bus-domain Quarantine, Silver incremental MERGE, SCD2 snapshots (`bookings`, `booking_passengers`, `payment_transactions`), Gold dims/facts/OBT/aggregates, and singular tests. |
| `dagster/foodorder_dagster/*` | `Bus-DE/dagster/bus_dagster/*` | `ADAPT` | Keep modular structure (`assets/`, `checks/`, `jobs/`, `resources/`, `schedules/`, `config.py`, `definitions.py`); replace Lakeflow asset with Databricks Spark JDBC extraction notebook/job + Volume verification + ordered dbt layers; omit FoodOrder `raw_table_assets.py`. |
| `dagster/workspace.yaml`, `requirements-dagster.txt` | `Bus-DE/dagster/...` | `ADAPT` | Point to `bus_dagster.definitions`. |
| `pyproject.toml`, `uv.lock` | `Bus-DE/pyproject.toml` (and per-service `pyproject.toml`) | `ADAPT` | Keep Python `>=3.12,<3.14` and compatible `dagster`/`dagster-dbt`/`dbt-databricks`/`databricks-sdk` version families without copying FoodOrder's lockfile blindly. |
| `powerbi/` | *(excluded)* | `EXCLUDE` | Power BI is explicitly out of scope. |
| `assets/`, food branding, banners, seed CSVs | *(excluded)* | `EXCLUDE` | FoodOrder branding and domain datasets must not be copied. |
