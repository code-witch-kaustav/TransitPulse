{{
  config(
    materialized='incremental',
    unique_key='route_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        TRIM(r.route_id) AS route_id,
        UPPER(TRIM(r.route_code)) AS route_code,
        TRIM(r.source_city_id) AS source_city_id,
        sc.city_name AS source_city_name,
        TRIM(r.destination_city_id) AS destination_city_id,
        dc.city_name AS destination_city_name,
        TRIM(r.source_stop_id) AS source_stop_id,
        TRIM(r.destination_stop_id) AS destination_stop_id,
        CAST(r.distance_km AS DECIMAL(6,2)) AS distance_km,
        CAST(r.estimated_duration_minutes AS INT) AS estimated_duration_minutes,
        CAST(r.is_active AS BOOLEAN) AS is_active,
        CAST(r.created_at AS TIMESTAMP) AS created_at,
        CAST(r.updated_at AS TIMESTAMP) AS updated_at,
        r.source_file,
        r.ingested_at,
        ROW_NUMBER() OVER (PARTITION BY r.route_id ORDER BY CAST(r.updated_at AS TIMESTAMP) DESC, r.ingested_at DESC) AS rn
    FROM {{ ref('br_routes') }} r
    LEFT JOIN {{ ref('eph_cities') }} sc ON sc.city_id = TRIM(r.source_city_id)
    LEFT JOIN {{ ref('eph_cities') }} dc ON dc.city_id = TRIM(r.destination_city_id)
    WHERE r.route_id IS NOT NULL
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
