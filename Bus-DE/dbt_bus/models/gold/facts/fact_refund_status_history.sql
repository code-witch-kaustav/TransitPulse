{{ config(materialized='incremental', unique_key='event_id', incremental_strategy='merge', file_format='delta') }}
-- Grain: 1 row per immutable refund status event.
SELECT
    event_id, ingestion_seq, refund_request_id, booking_id, booking_passenger_id,
    event_type, previous_status, new_status, amount, currency, event_timestamp, actor_type, reason
FROM {{ ref('stg_refund_event_history') }}
