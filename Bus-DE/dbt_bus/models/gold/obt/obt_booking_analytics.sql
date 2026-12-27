-- Grain: 1 row per passenger ticket enriched with booking, trip, route, operator, bus, and payment.
SELECT
    bp.booking_passenger_id,
    bp.ticket_id,
    b.booking_id,
    b.booking_reference,
    b.booking_status,
    bp.passenger_status,
    bp.seat_label,
    bp.fare_amount AS ticket_fare,
    b.passenger_count AS group_size,
    b.net_amount AS booking_net_amount,
    b.refunded_amount AS booking_refunded_amount,
    t.journey_date,
    t.departure_time,
    t.arrival_time,
    r.route_code,
    r.source_city_name,
    r.destination_city_name,
    r.distance_km,
    op.operator_name,
    bus.bus_name,
    bus.bus_type,
    bus.layout_template,
    p.payment_status,
    p.payment_method
FROM {{ ref('fact_booking_passengers') }} bp
JOIN {{ ref('fact_bookings') }} b ON b.booking_id = bp.booking_id
LEFT JOIN {{ ref('dim_trip') }} t ON t.trip_id = b.trip_id
LEFT JOIN {{ ref('dim_route') }} r ON r.route_id = t.route_id
LEFT JOIN {{ ref('dim_operator') }} op ON op.operator_id = t.operator_id
LEFT JOIN {{ ref('dim_bus') }} bus ON bus.bus_id = t.bus_id
LEFT JOIN {{ ref('fact_payments') }} p ON p.booking_id = b.booking_id
