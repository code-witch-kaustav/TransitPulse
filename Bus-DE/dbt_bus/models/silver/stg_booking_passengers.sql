{{
  config(
    materialized='incremental',
    unique_key='booking_passenger_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(booking_passenger_id AS STRING) AS booking_passenger_id,
    CAST(booking_id AS STRING) AS booking_id,
    UPPER(TRIM(ticket_id)) AS ticket_id,
    CAST(passenger_profile_id AS STRING) AS passenger_profile_id,
    TRIM(trip_seat_id) AS trip_seat_id,
    UPPER(TRIM(seat_label)) AS seat_label,
    TRIM(passenger_name) AS passenger_name,
    CAST(passenger_age AS INT) AS passenger_age,
    UPPER(TRIM(passenger_gender)) AS passenger_gender,
    CAST(fare_amount AS DECIMAL(10,2)) AS fare_amount,
    UPPER(TRIM(currency)) AS currency,
    UPPER(TRIM(passenger_status)) AS passenger_status,
    CAST(cancelled_at AS TIMESTAMP) AS cancelled_at,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY booking_passenger_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_booking_passengers') }}
    WHERE booking_passenger_id IS NOT NULL AND ticket_id IS NOT NULL AND CAST(fare_amount AS DECIMAL(10,2)) >= 0
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
