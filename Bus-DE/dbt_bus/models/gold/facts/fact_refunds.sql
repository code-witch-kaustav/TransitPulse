{{ config(materialized='incremental', unique_key='refund_request_id', incremental_strategy='merge', file_format='delta') }}
-- Grain: 1 row per passenger/booking refund request enriched with latest simulated execution.
SELECT
    rr.refund_request_id, rr.refund_reference, rr.booking_id, rr.booking_passenger_id,
    rr.payment_transaction_id, rr.requested_amount, rr.eligible_amount,
    rr.refund_percent_applied, rr.currency, rr.refund_status,
    rr.requested_at, rr.reviewed_at,
    rtx.simulator_refund_ref, rtx.refund_tx_status, rtx.processed_at
FROM {{ ref('stg_refund_requests') }} rr
LEFT JOIN {{ ref('stg_refund_transactions') }} rtx ON rtx.refund_request_id = rr.refund_request_id
