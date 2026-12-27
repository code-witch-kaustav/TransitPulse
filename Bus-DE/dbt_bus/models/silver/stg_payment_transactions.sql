{{
  config(
    materialized='incremental',
    unique_key='payment_transaction_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(payment_transaction_id AS STRING) AS payment_transaction_id,
    UPPER(TRIM(payment_reference)) AS payment_reference,
    CAST(booking_id AS STRING) AS booking_id,
    CAST(user_id AS STRING) AS user_id,
    CAST(amount AS DECIMAL(10,2)) AS amount,
    CAST(refunded_amount AS DECIMAL(10,2)) AS refunded_amount,
    UPPER(TRIM(currency)) AS currency,
    UPPER(TRIM(payment_method)) AS payment_method,
    UPPER(TRIM(payment_status)) AS payment_status,
    simulator_provider,
    CAST(checkout_expires_at AS TIMESTAMP) AS checkout_expires_at,
    CAST(paid_at AS TIMESTAMP) AS paid_at,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY payment_transaction_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_payment_transactions') }}
    WHERE payment_transaction_id IS NOT NULL AND CAST(amount AS DECIMAL(10,2)) >= 0 AND CAST(refunded_amount AS DECIMAL(10,2)) <= CAST(amount AS DECIMAL(10,2))
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
