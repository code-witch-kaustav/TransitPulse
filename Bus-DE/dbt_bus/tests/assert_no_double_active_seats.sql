SELECT trip_seat_id, COUNT(*) AS active_allocs
FROM {{ ref('stg_booking_seats') }}
WHERE is_active = TRUE
GROUP BY trip_seat_id
HAVING COUNT(*) > 1
