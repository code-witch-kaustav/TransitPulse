{{
  config(
    materialized='incremental',
    unique_key='stop_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    TRIM(stop_id) AS stop_id,
    TRIM(city_id) AS city_id,
    TRIM(stop_name) AS stop_name,
    TRIM(landmark) AS landmark,
    UPPER(TRIM(stop_type)) AS stop_type,
    CAST(latitude AS DECIMAL(9,6)) AS latitude,
    CAST(longitude AS DECIMAL(9,6)) AS longitude,
    CAST(is_active AS BOOLEAN) AS is_active,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY stop_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_stops') }}
    WHERE stop_id IS NOT NULL AND 1=1
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
