SELECT booking_id, 'booking' AS src FROM {{ ref('stg_bookings') }}
WHERE gross_amount < 0 OR net_amount < 0 OR refunded_amount < 0
UNION ALL
SELECT payment_transaction_id, 'payment' FROM {{ ref('stg_payment_transactions') }}
WHERE amount < 0 OR refunded_amount < 0
UNION ALL
SELECT refund_request_id, 'refund' FROM {{ ref('stg_refund_requests') }}
WHERE eligible_amount < 0
