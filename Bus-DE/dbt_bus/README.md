# dbt_bus — Bus Booking Platform Transformations

- `macros/generate_schema_name.sql` enforces exact Unity Catalog schemas (`bronze`, `quarantine`, `silver`, `gold`) in catalog `bus_booking`.
- `models/sources/sources.yml` is a logical metadata-only `landing_files` registry (`meta.volume_path`, `meta.file_format`).
- `macros/read_volume_source.sql` resolves that metadata and renders Databricks SQL `read_files()`.
- Bronze models (`models/bronze/br_*.sql`) use `-- depends_on: {{ source('landing_files', '<entity>') }}` and materialize physical Delta tables with `source_file` and `ingested_at` audit columns.
- Silver models consume Bronze via `ref()`, deduplicate idempotently, and preserve every immutable event transition.
- Snapshots (`bookings`, `booking_passengers`, `payment_transactions`) track observed SCD Type 2 row versions (distinct from append-only event history).
- Gold exposes dimensions, grain-documented facts (including `fact_booking_status_history`), `obt_booking_analytics`, and 9 aggregate marts.
