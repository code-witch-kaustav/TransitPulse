SELECT
    {{ lookup_surrogate_key(['passenger_id'], 'passenger') }} AS passenger_key,
    passenger_id, owner_user_id, full_name, age, gender, is_saved_profile, updated_at
FROM {{ ref('stg_passengers') }}
