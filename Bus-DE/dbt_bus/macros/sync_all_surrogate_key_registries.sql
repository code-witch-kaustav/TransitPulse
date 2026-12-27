{% macro sync_all_surrogate_key_registries() %}
    {% do sync_surrogate_key_registry(ref('stg_routes'), 'route', ['route_id']) %}
    {% do sync_surrogate_key_registry(ref('stg_operators'), 'operator', ['operator_id']) %}
    {% do sync_surrogate_key_registry(ref('stg_buses'), 'bus', ['bus_id']) %}
    {% do sync_surrogate_key_registry(ref('stg_trips'), 'trip', ['trip_id']) %}
    {% do sync_surrogate_key_registry(ref('stg_passengers'), 'passenger', ['passenger_id']) %}
{% endmacro %}
