{{
  config(
    materialized='incremental',
    unique_key='refund_transaction_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(refund_transaction_id AS STRING) AS refund_transaction_id,
    CAST(refund_request_id AS STRING) AS refund_request_id,
    CAST(payment_transaction_id AS STRING) AS payment_transaction_id,
    CAST(booking_id AS STRING) AS booking_id,
    UPPER(TRIM(simulator_refund_ref)) AS simulator_refund_ref,
    CAST(amount AS DECIMAL(10,2)) AS amount,
    UPPER(TRIM(currency)) AS currency,
    UPPER(TRIM(refund_tx_status)) AS refund_tx_status,
    gateway_message,
    CAST(processed_at AS TIMESTAMP) AS processed_at,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY refund_transaction_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_refund_transactions') }}
    WHERE refund_transaction_id IS NOT NULL AND CAST(amount AS DECIMAL(10,2)) >= 0
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
