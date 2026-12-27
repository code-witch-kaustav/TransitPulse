{{ config(materialized='incremental', unique_key='booking_id', incremental_strategy='merge', file_format='delta') }}
-- Grain: 1 row per parent booking (`booking_id` / public Booking ID `booking_reference`)
SELECT
    b.booking_id,
    b.booking_reference,
    CAST(date_format(t.journey_date, 'yyyyMMdd') AS INT) AS journey_date_key,
    t.route_id,
    t.operator_id,
    t.bus_id,
    b.trip_id,
    b.user_id,
    b.booking_status,
    b.passenger_count,
    b.gross_amount,
    b.discount_amount,
    b.net_amount,
    b.refunded_amount,
    (b.net_amount - b.refunded_amount) AS net_retained_amount,
    b.currency,
    b.confirmed_at,
    b.cancelled_at,
    b.created_at,
    b.updated_at
FROM {{ ref('stg_bookings') }} b
LEFT JOIN {{ ref('stg_trips') }} t ON t.trip_id = b.trip_id
