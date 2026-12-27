SELECT
    CAST(payment_transaction_id AS STRING) AS record_id,
    'br_payment_transactions' AS source_table,
    CASE
        WHEN payment_transaction_id IS NULL OR booking_id IS NULL THEN 'MISSING_KEY'
        WHEN CAST(amount AS DECIMAL(10,2)) < 0 OR CAST(refunded_amount AS DECIMAL(10,2)) < 0 THEN 'NEGATIVE_AMOUNT'
        WHEN CAST(refunded_amount AS DECIMAL(10,2)) > CAST(amount AS DECIMAL(10,2)) THEN 'REFUND_EXCEEDS_PAYMENT'
        ELSE 'INVALID_STATUS'
    END AS reason_code,
    to_json(named_struct('payment_reference', payment_reference, 'amount', amount, 'payment_status', payment_status)) AS payload_json,
    source_file,
    current_timestamp() AS quarantined_at
FROM {{ ref('br_payment_transactions') }}
WHERE payment_transaction_id IS NULL
   OR booking_id IS NULL
   OR CAST(amount AS DECIMAL(10,2)) < 0
   OR CAST(refunded_amount AS DECIMAL(10,2)) < 0
   OR CAST(refunded_amount AS DECIMAL(10,2)) > CAST(amount AS DECIMAL(10,2))
   OR payment_status NOT IN ('CREATED','PENDING','SUCCESS','FAILED','DECLINED','EXPIRED','PARTIALLY_REFUNDED','REFUNDED')
