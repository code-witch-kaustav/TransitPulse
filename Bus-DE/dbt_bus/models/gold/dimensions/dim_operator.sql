SELECT
    {{ lookup_surrogate_key(['operator_id'], 'operator') }} AS operator_key,
    operator_id, operator_code, operator_name, rating, is_active
FROM {{ ref('stg_operators') }}
