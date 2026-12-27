{{
  config(
    materialized='incremental',
    unique_key='user_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(user_id AS STRING) AS user_id,
    LOWER(TRIM(email)) AS email,
    TRIM(full_name) AS full_name,
    LOWER(TRIM(role)) AS role,
    CAST(is_active AS BOOLEAN) AS is_active,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY user_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_users') }}
    WHERE user_id IS NOT NULL AND 1=1
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
