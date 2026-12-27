{{ config(materialized='incremental', unique_key='booking_passenger_id', incremental_strategy='merge', file_format='delta') }}
-- Grain: 1 row per passenger ticket (`booking_passenger_id` / public Ticket ID `ticket_id`)
SELECT
    bp.booking_passenger_id,
    bp.booking_id,
    b.booking_reference,
    bp.ticket_id,
    b.trip_id,
    bp.trip_seat_id,
    bp.seat_label,
    bp.passenger_age,
    bp.passenger_gender,
    bp.fare_amount,
    bp.currency,
    bp.passenger_status,
    bp.cancelled_at,
    bp.created_at,
    bp.updated_at
FROM {{ ref('stg_booking_passengers') }} bp
LEFT JOIN {{ ref('stg_bookings') }} b ON b.booking_id = bp.booking_id
