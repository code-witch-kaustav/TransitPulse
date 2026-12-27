SELECT CAST(created_at AS DATE) AS booking_date, COUNT(*) AS total_bookings,
       SUM(CASE WHEN booking_status IN ('CONFIRMED','PARTIALLY_CANCELLED') THEN 1 ELSE 0 END) AS active_bookings,
       SUM(passenger_count) AS total_passengers, SUM(net_amount) AS gross_booking_value,
       SUM(refunded_amount) AS total_refunded
FROM {{ ref('fact_bookings') }} GROUP BY 1
