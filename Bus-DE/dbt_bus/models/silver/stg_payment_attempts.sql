{{
  config(
    materialized='incremental',
    unique_key='payment_attempt_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(payment_attempt_id AS STRING) AS payment_attempt_id,
    CAST(payment_transaction_id AS STRING) AS payment_transaction_id,
    CAST(attempt_number AS INT) AS attempt_number,
    UPPER(TRIM(payment_method)) AS payment_method,
    test_instrument_ref,
    UPPER(TRIM(simulated_scenario)) AS simulated_scenario,
    UPPER(TRIM(attempt_status)) AS attempt_status,
    gateway_response_code,
    gateway_message,
    CAST(attempted_at AS TIMESTAMP) AS attempted_at,
    CAST(completed_at AS TIMESTAMP) AS completed_at,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY payment_attempt_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_payment_attempts') }}
    WHERE payment_attempt_id IS NOT NULL AND 1=1
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
