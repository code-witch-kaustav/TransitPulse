-- depends_on: {{ source('landing_files', 'passenger_event_history') }}

{{
  config(
    materialized='table',
    file_format='delta'
  )
}}

SELECT
    *,
    _metadata.file_path AS source_file,
    current_timestamp() AS ingested_at
FROM {{ read_volume_source('landing_files', 'passenger_event_history') }}
