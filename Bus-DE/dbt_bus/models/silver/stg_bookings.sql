{{
  config(
    materialized='incremental',
    unique_key='booking_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(booking_id AS STRING) AS booking_id,
    UPPER(TRIM(booking_reference)) AS booking_reference,
    CAST(user_id AS STRING) AS user_id,
    TRIM(trip_id) AS trip_id,
    UPPER(TRIM(booking_status)) AS booking_status,
    CAST(passenger_count AS INT) AS passenger_count,
    CAST(gross_amount AS DECIMAL(10,2)) AS gross_amount,
    CAST(discount_amount AS DECIMAL(10,2)) AS discount_amount,
    CAST(net_amount AS DECIMAL(10,2)) AS net_amount,
    CAST(refunded_amount AS DECIMAL(10,2)) AS refunded_amount,
    UPPER(TRIM(currency)) AS currency,
    CAST(confirmed_at AS TIMESTAMP) AS confirmed_at,
    CAST(cancelled_at AS TIMESTAMP) AS cancelled_at,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY booking_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_bookings') }}
    WHERE booking_id IS NOT NULL AND booking_reference IS NOT NULL AND CAST(net_amount AS DECIMAL(10,2)) >= 0 AND booking_status IN ('PENDING_PAYMENT','CONFIRMED','PARTIALLY_CANCELLED','CANCELLED','EXPIRED','FAILED')
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
