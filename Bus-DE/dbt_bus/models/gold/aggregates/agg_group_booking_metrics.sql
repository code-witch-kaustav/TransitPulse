SELECT CASE WHEN passenger_count = 1 THEN 'SOLO' WHEN passenger_count <= 3 THEN 'SMALL_GROUP_2_3' ELSE 'FAMILY_GROUP_4_PLUS' END AS group_bucket,
       COUNT(*) AS bookings, SUM(passenger_count) AS total_passengers, SUM(net_amount) AS gross_amount
FROM {{ ref('fact_bookings') }} GROUP BY 1
