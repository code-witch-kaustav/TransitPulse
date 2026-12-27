SELECT
    {{ lookup_surrogate_key(['bus_id'], 'bus') }} AS bus_key,
    bus_id, operator_id, registration_ref, bus_name, bus_type,
    layout_template, total_seats, has_upper_deck, amenities, is_active
FROM {{ ref('stg_buses') }}
