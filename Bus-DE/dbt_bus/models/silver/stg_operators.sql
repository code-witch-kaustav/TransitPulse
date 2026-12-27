{{
  config(
    materialized='incremental',
    unique_key='operator_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    TRIM(operator_id) AS operator_id,
    UPPER(TRIM(operator_code)) AS operator_code,
    TRIM(operator_name) AS operator_name,
    LOWER(TRIM(contact_email)) AS contact_email,
    TRIM(contact_phone) AS contact_phone,
    CAST(rating AS DECIMAL(2,1)) AS rating,
    CAST(is_active AS BOOLEAN) AS is_active,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY operator_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_operators') }}
    WHERE operator_id IS NOT NULL AND 1=1
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
