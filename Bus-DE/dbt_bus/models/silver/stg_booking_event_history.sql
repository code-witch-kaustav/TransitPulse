{{
  config(
    materialized='incremental',
    unique_key='event_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH deduped AS (
    SELECT
        CAST(event_id AS STRING) AS event_id, CAST(ingestion_seq AS BIGINT) AS ingestion_seq, CAST(booking_id AS STRING) AS booking_id, UPPER(TRIM(booking_reference)) AS booking_reference, event_type, previous_status, new_status, CAST(event_timestamp AS TIMESTAMP) AS event_timestamp, actor_type, actor_id, reason, metadata_json, CAST(created_at AS TIMESTAMP) AS created_at, source_file, ingested_at,
        ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY ingested_at ASC) AS rn
    FROM {{ ref('br_booking_event_history') }}
    WHERE event_id IS NOT NULL AND event_id NOT IN (SELECT record_id FROM {{ ref('quarantine_conflicting_events') }})
)
SELECT * EXCEPT (rn)
FROM deduped
WHERE rn = 1
