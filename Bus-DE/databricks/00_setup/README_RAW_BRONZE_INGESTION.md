# Raw → Bronze Ingestion Guide (Databricks Spark JDBC + dbt `read_files()`)

1. **Create catalog, schemas, and Volume** (run `01_create_catalog_and_schemas.ipynb` once):
   - Catalog: `bus_booking`
   - Schemas: `raw`, `bronze`, `quarantine`, `silver`, `gold`
   - Volume: `/Volumes/bus_booking/raw/landing_files/`

2. **Create a read-only Neon ingestion role** (run in Neon SQL Editor as owner):
   ```sql
   CREATE ROLE bus_jdbc_reader WITH LOGIN PASSWORD '<STRONG_PASSWORD>';
   GRANT CONNECT ON DATABASE bus_booking_db TO bus_jdbc_reader;
   GRANT USAGE ON SCHEMA raw TO bus_jdbc_reader;
   GRANT SELECT ON ALL TABLES IN SCHEMA raw TO bus_jdbc_reader;
   ALTER DEFAULT PRIVILEGES IN SCHEMA raw GRANT SELECT ON TABLES TO bus_jdbc_reader;
   ```

3. **Store credentials in Databricks Secret Scope `bus_booking`** (never in Git!):
   ```powershell
   databricks secrets create-scope bus_booking --profile AI_DE
   databricks secrets put-secret bus_booking neon_jdbc_url --string-value "jdbc:postgresql://<HOST>:5432/bus_booking_db?sslmode=require" --profile AI_DE
   databricks secrets put-secret bus_booking neon_username --string-value "bus_jdbc_reader" --profile AI_DE
   databricks secrets put-secret bus_booking neon_password --string-value "<STRONG_PASSWORD>" --profile AI_DE
   ```

4. **Test JDBC reachability in Databricks Free Edition** with a tiny `LIMIT 1` read before scheduling the full extraction job. If Free Edition blocks outbound TCP 5432, report the exact error before switching architectures.

5. **Configure a Databricks Job** pointing to `02_extract_neon_to_volume_incremental.ipynb` with **Max Concurrent Runs = 1** and record its Job ID as `DATABRICKS_EXTRACTION_JOB_ID` in local `.env`.

6. **Materialize Bronze Delta tables via dbt (NO PySpark Raw-to-Bronze job)**:
   - `Bus-DE/dbt_bus/models/sources/sources.yml` holds the logical `landing_files` metadata registry (`meta.volume_path`, `meta.file_format`).
   - `Bus-DE/dbt_bus/macros/read_volume_source.sql` resolves that metadata and renders Databricks SQL `read_files(..., format => 'csv', header => true)`.
   - Each `br_*.sql` model uses `-- depends_on: {{ source('landing_files', '<entity>') }}` and adds `source_file` (`_metadata.file_path`) and `ingested_at` (`current_timestamp()`).
