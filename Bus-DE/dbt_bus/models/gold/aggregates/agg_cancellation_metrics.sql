SELECT booking_status, COUNT(*) AS booking_count, SUM(refunded_amount) AS refunded_amount
FROM {{ ref('fact_bookings') }} GROUP BY 1
