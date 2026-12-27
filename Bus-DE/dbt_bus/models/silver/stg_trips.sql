{{
  config(
    materialized='incremental',
    unique_key='trip_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    TRIM(trip_id) AS trip_id,
    TRIM(route_id) AS route_id,
    TRIM(bus_id) AS bus_id,
    TRIM(operator_id) AS operator_id,
    CAST(journey_date AS DATE) AS journey_date,
    CAST(departure_time AS TIMESTAMP) AS departure_time,
    CAST(arrival_time AS TIMESTAMP) AS arrival_time,
    CAST(base_fare AS DECIMAL(10,2)) AS base_fare,
    UPPER(TRIM(currency)) AS currency,
    UPPER(TRIM(trip_status)) AS trip_status,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY trip_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_trips') }}
    WHERE trip_id IS NOT NULL AND CAST(base_fare AS DECIMAL(10,2)) >= 0
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
