{{
  config(
    materialized='incremental',
    unique_key='booking_seat_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(booking_seat_id AS STRING) AS booking_seat_id,
    CAST(booking_id AS STRING) AS booking_id,
    CAST(booking_passenger_id AS STRING) AS booking_passenger_id,
    TRIM(trip_id) AS trip_id,
    TRIM(trip_seat_id) AS trip_seat_id,
    UPPER(TRIM(seat_label)) AS seat_label,
    UPPER(TRIM(allocation_status)) AS allocation_status,
    CAST(is_active AS BOOLEAN) AS is_active,
    CAST(allocated_at AS TIMESTAMP) AS allocated_at,
    CAST(released_at AS TIMESTAMP) AS released_at,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY booking_seat_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_booking_seats') }}
    WHERE booking_seat_id IS NOT NULL AND 1=1
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
