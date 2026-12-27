SELECT
    TRIM(city_id) AS city_id,
    TRIM(city_name) AS city_name,
    TRIM(state) AS state,
    CAST(is_hub AS BOOLEAN) AS is_hub,
    CAST(updated_at AS TIMESTAMP) AS updated_at,
    source_file,
    ingested_at
FROM (
    SELECT *,
           ROW_NUMBER() OVER (PARTITION BY city_id ORDER BY CAST(updated_at AS TIMESTAMP) DESC, ingested_at DESC) AS rn
    FROM {{ ref('br_cities') }}
    WHERE city_id IS NOT NULL
)
WHERE rn = 1
