SELECT o.operator_id, o.operator_name, COUNT(DISTINCT b.booking_id) AS bookings,
       SUM(b.passenger_count) AS passengers, SUM(b.net_amount - b.refunded_amount) AS net_revenue,
       {{ safe_divide("SUM(CASE WHEN b.booking_status = 'CANCELLED' THEN 1 ELSE 0 END)", "COUNT(*)") }} AS cancellation_rate
FROM {{ ref('fact_bookings') }} b
JOIN {{ ref('dim_operator') }} o ON o.operator_id = b.operator_id
GROUP BY 1,2
