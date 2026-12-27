SELECT booking_id, COUNT(*) AS open_rows
FROM {{ ref('snap_bookings') }}
WHERE dbt_valid_to IS NULL
GROUP BY booking_id
HAVING COUNT(*) > 1
