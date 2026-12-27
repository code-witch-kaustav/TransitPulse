SELECT t.trip_id, t.journey_date, COUNT(ts.trip_seat_id) AS total_seats,
       SUM(CASE WHEN ts.seat_status = 'BOOKED' THEN 1 ELSE 0 END) AS booked_seats,
       {{ safe_divide("SUM(CASE WHEN ts.seat_status = 'BOOKED' THEN 1 ELSE 0 END)", "COUNT(ts.trip_seat_id)") }} AS occupancy_rate
FROM {{ ref('dim_trip') }} t
LEFT JOIN {{ ref('stg_trip_seats') }} ts ON ts.trip_id = t.trip_id
GROUP BY 1,2
