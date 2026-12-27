{{
  config(
    materialized='incremental',
    unique_key='refund_request_id',
    incremental_strategy='merge',
    file_format='delta'
  )
}}

WITH ranked AS (
    SELECT
        
    CAST(refund_request_id AS STRING) AS refund_request_id,
    UPPER(TRIM(refund_reference)) AS refund_reference,
    CAST(booking_id AS STRING) AS booking_id,
    CAST(booking_passenger_id AS STRING) AS booking_passenger_id,
    CAST(payment_transaction_id AS STRING) AS payment_transaction_id,
    CAST(requested_amount AS DECIMAL(10,2)) AS requested_amount,
    CAST(eligible_amount AS DECIMAL(10,2)) AS eligible_amount,
    UPPER(TRIM(currency)) AS currency,
    CAST(refund_percent_applied AS DECIMAL(5,2)) AS refund_percent_applied,
    reason,
    UPPER(TRIM(refund_status)) AS refund_status,
    merchant_decision_reason,
    CAST(requested_at AS TIMESTAMP) AS requested_at,
    CAST(reviewed_at AS TIMESTAMP) AS reviewed_at,
    CAST(created_at AS TIMESTAMP) AS created_at,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
,
        ROW_NUMBER() OVER (
            PARTITION BY refund_request_id
            ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC
        ) AS rn
    FROM {{ ref('br_refund_requests') }}
    WHERE refund_request_id IS NOT NULL AND CAST(eligible_amount AS DECIMAL(10,2)) >= 0
)
SELECT * EXCEPT (rn)
FROM ranked
WHERE rn = 1
