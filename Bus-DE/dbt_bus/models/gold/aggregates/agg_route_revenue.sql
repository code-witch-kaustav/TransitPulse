SELECT r.route_id, r.route_code, r.source_city_name, r.destination_city_name,
       COUNT(DISTINCT b.booking_id) AS bookings, SUM(b.net_amount - b.refunded_amount) AS net_revenue
FROM {{ ref('fact_bookings') }} b
JOIN {{ ref('dim_route') }} r ON r.route_id = b.route_id
GROUP BY 1,2,3,4
