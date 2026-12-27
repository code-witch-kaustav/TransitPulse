WITH grouped AS (
    SELECT
        event_id,
        COUNT(*) AS row_cnt,
        COUNT(DISTINCT concat_ws('|', coalesce(booking_id,''), coalesce(previous_status,''), coalesce(new_status,''), coalesce(CAST(ingestion_seq AS STRING),''))) AS distinct_payloads,
        MIN(source_file) AS source_file
    FROM {{ ref('br_booking_event_history') }}
    GROUP BY event_id
    HAVING COUNT(DISTINCT concat_ws('|', coalesce(booking_id,''), coalesce(previous_status,''), coalesce(new_status,''), coalesce(CAST(ingestion_seq AS STRING),''))) > 1
)
SELECT
    CAST(event_id AS STRING) AS record_id,
    'br_booking_event_history' AS source_table,
    'CONFLICTING_EVENT_ID_PAYLOAD' AS reason_code,
    to_json(named_struct('row_cnt', row_cnt, 'distinct_payloads', distinct_payloads)) AS payload_json,
    source_file,
    current_timestamp() AS quarantined_at
FROM grouped
