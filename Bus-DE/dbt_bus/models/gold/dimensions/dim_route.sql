SELECT
    {{ lookup_surrogate_key(['route_id'], 'route') }} AS route_key,
    route_id, route_code, source_city_id, source_city_name,
    destination_city_id, destination_city_name,
    source_stop_id, destination_stop_id, distance_km, estimated_duration_minutes, is_active
FROM {{ ref('stg_routes') }}
