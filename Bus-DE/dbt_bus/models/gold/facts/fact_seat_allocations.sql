{{ config(materialized='incremental', unique_key='event_id', incremental_strategy='merge', file_format='delta') }}
-- Grain: 1 row per immutable seat allocation event (`event_id`).
SELECT
    event_id, ingestion_seq, trip_id, trip_seat_id, booking_id, booking_passenger_id,
    event_type, previous_status, new_status, event_timestamp, actor_type, reason
FROM {{ ref('stg_seat_allocation_history') }}
