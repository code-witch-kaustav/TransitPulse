# System Architecture

```text
                    +-------------------------------------------+
                    |             End Users / Staff             |
                    |  Passenger Browser     Merchant Browser   |
                    +----------+--------------------+-----------+
                               |                    |
                               v                    v
                    +--------------------+  +-------------------+
                    |  UI/Bus-Booking-UI |  |   UI/BusPay-UI    |
                    | React+TS+Vite 5173 |  |React+TS+Vite 5174 |
                    +----+--------+------+  +---------+---------+
                         |        |                   |
            REST API     |        | Chat API          | Merchant REST API
                         |        v                   |
                         |  +-------------------+     |
                         |  |   Agentic-AI      |     |
                         |  | LangGraph + Groq  |     |
                         |  |   FastAPI :8001   |     |
                         |  +---------+---------+     |
                         |            | Approved      |
                         |            | Tool Calls    |
                         v            v               v
                    +-------------------------------------------+
                    |            FastAPI Backend :8000          |
                    |   Auth, Search, Seats, Holds, Bookings,   |
                    |  Tickets (PDF/PNG/ZIP/QR), BusPay Sim,    |
                    |  Policy, Refunds, Webhooks, Notifications |
                    +---------------------+---------------------+
                                          | SQLAlchemy 2.x (TX + locks)
                                          v
                    +-------------------------------------------+
                    |        Neon PostgreSQL (Source of Truth)  |
                    |           bus_booking_db.raw              |
                    |   Current-state + Append-only history +   |
                    |    event_ingestion_counters + outbox      |
                    +---------------------+---------------------+
                                          | Spark JDBC (inside Databricks)
                                          v
                    +-------------------------------------------+
                    |   Databricks Unity Catalog: bus_booking   |
                    | /Volumes/bus_booking/raw/landing_files/   |
                    |     entity/YYYY-MM-DD/*.csv + _checkpoints|
                    +---------------------+---------------------+
                                          | dbt read_files() macro
                                          v
                    +-------------------------------------------+
                    |     dbt_bus (Physical Delta Tables)       |
                    |   bronze -> quarantine -> silver ->       |
                    |   snapshots -> gold (dims/facts/obt/agg)  |
                    +---------------------+---------------------+
                                          ^
                                          | Orchestration & Checks
                    +-------------------------------------------+
                    |                  Dagster                  |
                    |   Spark JDBC trigger -> Volume check ->   |
                    |   dbt Bronze/Quarantine/Silver/Snap/Gold  |
                    +-------------------------------------------+
```

## Non-Negotiable Boundaries
- **FastAPI** owns all operational business rules, seat locking, ticket generation, BusPay verification, and refund policy calculations.
- **Agentic-AI** has zero direct database/SQL/Neon/MCP access; it calls approved FastAPI tools only.
- **Neon** is the single transactional database (`bus_booking_db.raw`); no second local Postgres is included.
- **Databricks** is analytical only: query-based Spark JDBC extraction writes entity/date CSVs to the Raw Volume, and `dbt_bus` materializes physical Bronze Delta tables via `read_files()`.
- **Excluded by design:** Power BI, Kafka, Airflow, Databricks Asset Bundles (DABs), log-based CDC, local/FastAPI Python JDBC extractors, and real payment gateways.
