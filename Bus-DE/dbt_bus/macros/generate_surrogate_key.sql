{# Deterministic natural-key hash + persistent BIGINT surrogate-key registry.
   Note: Run Gold builds with single writer (threads=1, Job max_concurrent_runs=1). #}
{% macro surrogate_key_hash(field_list) %}
    sha2(
        to_json(
            named_struct(
                {% for field in field_list %}
                    '{{ field.split(".")[-1] }}',
                    coalesce(cast({{ field }} as string), '__dbt_null__')
                    {% if not loop.last %},{% endif %}
                {% endfor %}
            )
        ),
        256
    )
{% endmacro %}

{% macro sync_surrogate_key_registry(source_relation, entity_name, field_list) %}
    {% if execute %}
        {% set registry = target.catalog ~ '.gold.surrogate_key_registry' %}
        {% set candidates = target.catalog ~ '.gold._surrogate_key_registry_candidates' %}

        {% do run_query('CREATE SCHEMA IF NOT EXISTS ' ~ target.catalog ~ '.gold') %}
        {% set create_sql %}
            CREATE TABLE IF NOT EXISTS {{ registry }} (
                surrogate_key BIGINT NOT NULL,
                entity_name STRING NOT NULL,
                natural_key_hash STRING NOT NULL
            ) USING DELTA
        {% endset %}
        {% do run_query(create_sql) %}

        {% set max_res = run_query(
            "SELECT COALESCE(MAX(surrogate_key), 0) FROM " ~ registry ~ " WHERE entity_name = '" ~ entity_name ~ "'"
        ) %}
        {% set current_max = max_res.columns[0].values()[0] | int %}

        {% set proj = [] %}
        {% set sort_cols = [] %}
        {% for f in field_list %}
            {% do proj.append(f ~ ' AS sort_key_' ~ loop.index0) %}
            {% do sort_cols.append('sort_key_' ~ loop.index0) %}
        {% endfor %}

        {% set build_sql %}
            CREATE OR REPLACE TABLE {{ candidates }} USING DELTA AS
            WITH src_keys AS (
                SELECT DISTINCT
                    {{ surrogate_key_hash(field_list) }} AS natural_key_hash,
                    {{ proj | join(', ') }}
                FROM {{ source_relation }}
                WHERE {% for f in field_list %}{{ f }} IS NOT NULL{% if not loop.last %} AND {% endif %}{% endfor %}
            ),
            new_keys AS (
                SELECT s.*
                FROM src_keys s
                LEFT ANTI JOIN {{ registry }} r
                  ON r.entity_name = '{{ entity_name }}'
                 AND r.natural_key_hash = s.natural_key_hash
            )
            SELECT
                CAST({{ current_max }} + ROW_NUMBER() OVER (ORDER BY {{ sort_cols | join(', ') }}) AS BIGINT) AS surrogate_key,
                '{{ entity_name }}' AS entity_name,
                natural_key_hash
            FROM new_keys
        {% endset %}
        {% do run_query(build_sql) %}
        {% do run_query('INSERT INTO ' ~ registry ~ ' SELECT surrogate_key, entity_name, natural_key_hash FROM ' ~ candidates) %}
        {% do run_query('DROP TABLE IF EXISTS ' ~ candidates) %}
    {% endif %}
{% endmacro %}

{% macro lookup_surrogate_key(field_list, entity_name) %}
    (
        SELECT MAX(reg.surrogate_key)
        FROM {{ target.catalog }}.gold.surrogate_key_registry AS reg
        WHERE reg.entity_name = '{{ entity_name }}'
          AND reg.natural_key_hash = {{ surrogate_key_hash(field_list) }}
    )
{% endmacro %}
