{{
  config(
    materialized='incremental',
    unique_key='passenger_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(passenger_id AS STRING) AS passenger_id,
    CAST(owner_user_id AS STRING) AS owner_user_id,
    TRIM(full_name) AS full_name,
    CAST(age AS INT) AS age,
    UPPER(TRIM(gender)) AS gender,
    CAST(is_saved_profile AS BOOLEAN) AS is_saved_profile,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY passenger_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_passengers') }}
    WHERE passenger_id IS NOT NULL AND 1=1
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
