SELECT event_id, booking_id, ingestion_seq
FROM {{ ref('fact_booking_status_history') }}
WHERE ingestion_seq IS NULL OR ingestion_seq <= 0
