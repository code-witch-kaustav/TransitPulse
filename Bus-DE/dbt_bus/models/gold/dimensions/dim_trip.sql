SELECT
    {{ lookup_surrogate_key(['trip_id'], 'trip') }} AS trip_key,
    trip_id, route_id, bus_id, operator_id, journey_date,
    departure_time, arrival_time, base_fare, currency, trip_status
FROM {{ ref('stg_trips') }}
