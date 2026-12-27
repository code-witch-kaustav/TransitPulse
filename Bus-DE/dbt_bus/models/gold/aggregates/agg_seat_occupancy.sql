SELECT deck, seat_type, COUNT(*) AS total_seats,
       SUM(CASE WHEN seat_status = 'BOOKED' THEN 1 ELSE 0 END) AS booked_seats,
       SUM(CASE WHEN seat_status = 'AVAILABLE' THEN 1 ELSE 0 END) AS available_seats
FROM {{ ref('stg_trip_seats') }} GROUP BY 1,2
