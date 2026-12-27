{{ config(materialized='incremental', unique_key='payment_attempt_id', incremental_strategy='merge', file_format='delta') }}
-- Grain: 1 row per simulated BusPay payment attempt.
SELECT
    payment_attempt_id, payment_transaction_id, attempt_number,
    payment_method, simulated_scenario, attempt_status,
    gateway_response_code, attempted_at, completed_at
FROM {{ ref('stg_payment_attempts') }}
