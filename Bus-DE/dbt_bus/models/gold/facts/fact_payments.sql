{{ config(materialized='incremental', unique_key='payment_transaction_id', incremental_strategy='merge', file_format='delta') }}
-- Grain: 1 row per logical BusPay payment transaction (`payment_transaction_id`).
SELECT
    p.payment_transaction_id, p.payment_reference, p.booking_id, b.booking_reference,
    p.amount, p.refunded_amount, (p.amount - p.refunded_amount) AS net_amount,
    p.currency, p.payment_method, p.payment_status, p.simulator_provider,
    p.paid_at, p.created_at, p.updated_at
FROM {{ ref('stg_payment_transactions') }} p
LEFT JOIN {{ ref('stg_bookings') }} b ON b.booking_id = p.booking_id
