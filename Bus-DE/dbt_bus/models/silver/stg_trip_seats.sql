{{
  config(
    materialized='incremental',
    unique_key='trip_seat_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    TRIM(trip_seat_id) AS trip_seat_id,
    TRIM(trip_id) AS trip_id,
    UPPER(TRIM(seat_label)) AS seat_label,
    UPPER(TRIM(seat_type)) AS seat_type,
    UPPER(TRIM(deck)) AS deck,
    CAST(row_num AS INT) AS row_num,
    CAST(col_num AS INT) AS col_num,
    CAST(is_window AS BOOLEAN) AS is_window,
    CAST(is_aisle AS BOOLEAN) AS is_aisle,
    CAST(is_ladies_reserved AS BOOLEAN) AS is_ladies_reserved,
    CAST(fare_amount AS DECIMAL(10,2)) AS fare_amount,
    UPPER(TRIM(currency)) AS currency,
    UPPER(TRIM(seat_status)) AS seat_status,
    CAST(version AS INT) AS version,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY trip_seat_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_trip_seats') }}
    WHERE trip_seat_id IS NOT NULL AND CAST(fare_amount AS DECIMAL(10,2)) >= 0
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
