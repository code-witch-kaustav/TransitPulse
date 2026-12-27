-- Verify exact Unity Catalog schemas (no default_bronze / default_silver prefixes)
SHOW SCHEMAS IN bus_booking;

-- Verify physical Bronze Delta tables (must be MANAGED/EXTERNAL tables, never VIEWs)
SELECT table_schema, table_name, table_type
FROM bus_booking.information_schema.tables
WHERE table_schema IN ('bronze', 'quarantine', 'silver', 'gold')
ORDER BY table_schema, table_name;

-- Verify mandatory CONFIRMED -> CANCELLED -> CONFIRMED transition history in Gold
SELECT booking_reference, ingestion_seq, previous_status, new_status, event_timestamp
FROM bus_booking.gold.fact_booking_status_history
ORDER BY booking_reference, ingestion_seq
LIMIT 50;
