{{ config(materialized='incremental', unique_key='event_id', incremental_strategy='merge', file_format='delta') }}
-- Grain: 1 row per immutable booking status event (`event_id`).
-- KEY FACT proving the full CONFIRMED -> CANCELLED -> CONFIRMED sequence in ingestion_seq order.
SELECT
    e.event_id,
    e.ingestion_seq,
    e.booking_id,
    e.booking_reference,
    e.event_type,
    e.previous_status,
    e.new_status,
    e.event_timestamp,
    e.actor_type,
    e.actor_id,
    e.reason,
    ROW_NUMBER() OVER (PARTITION BY e.booking_id ORDER BY e.ingestion_seq ASC) AS transition_seq_num,
    CASE WHEN e.previous_status = 'CANCELLED' AND e.new_status = 'CONFIRMED' THEN TRUE ELSE FALSE END AS is_reactivation_event,
    e.source_file,
    e.ingested_at
FROM {{ ref('stg_booking_event_history') }} e
