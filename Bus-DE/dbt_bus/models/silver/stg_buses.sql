{{
  config(
    materialized='incremental',
    unique_key='bus_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    TRIM(bus_id) AS bus_id,
    TRIM(operator_id) AS operator_id,
    UPPER(TRIM(registration_ref)) AS registration_ref,
    TRIM(bus_name) AS bus_name,
    UPPER(TRIM(bus_type)) AS bus_type,
    UPPER(TRIM(layout_template)) AS layout_template,
    CAST(total_seats AS INT) AS total_seats,
    CAST(has_upper_deck AS BOOLEAN) AS has_upper_deck,
    amenities,
    CAST(is_active AS BOOLEAN) AS is_active,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY bus_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_buses') }}
    WHERE bus_id IS NOT NULL AND 1=1
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
