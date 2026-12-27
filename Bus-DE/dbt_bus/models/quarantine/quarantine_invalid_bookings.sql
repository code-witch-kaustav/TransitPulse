SELECT
    CAST(booking_id AS STRING) AS record_id,
    'br_bookings' AS source_table,
    CASE
        WHEN booking_id IS NULL OR booking_reference IS NULL THEN 'MISSING_KEY'
        WHEN CAST(gross_amount AS DECIMAL(10,2)) < 0 OR CAST(net_amount AS DECIMAL(10,2)) < 0 THEN 'NEGATIVE_AMOUNT'
        WHEN CAST(refunded_amount AS DECIMAL(10,2)) > CAST(net_amount AS DECIMAL(10,2)) THEN 'REFUND_EXCEEDS_NET'
        WHEN booking_status NOT IN ('PENDING_PAYMENT','CONFIRMED','PARTIALLY_CANCELLED','CANCELLED','EXPIRED','FAILED') THEN 'INVALID_STATUS'
        ELSE 'UNKNOWN'
    END AS reason_code,
    to_json(named_struct(
        'booking_reference', booking_reference,
        'trip_id', trip_id,
        'booking_status', booking_status,
        'net_amount', net_amount
    )) AS payload_json,
    source_file,
    current_timestamp() AS quarantined_at
FROM {{ ref('br_bookings') }}
WHERE booking_id IS NULL
   OR booking_reference IS NULL
   OR CAST(gross_amount AS DECIMAL(10,2)) < 0
   OR CAST(net_amount AS DECIMAL(10,2)) < 0
   OR CAST(refunded_amount AS DECIMAL(10,2)) > CAST(net_amount AS DECIMAL(10,2))
   OR booking_status NOT IN ('PENDING_PAYMENT','CONFIRMED','PARTIALLY_CANCELLED','CANCELLED','EXPIRED','FAILED')
