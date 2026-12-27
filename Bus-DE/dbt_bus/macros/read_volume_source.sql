{% macro read_volume_source(source_name, table_name) %}
  {% if execute %}
    {% set matches = graph.sources.values()
        | selectattr("source_name", "equalto", source_name)
        | selectattr("name", "equalto", table_name)
        | list %}
    {% if matches | length == 0 %}
      {{ exceptions.raise_compiler_error(
          "read_volume_source: source '" ~ source_name ~ "." ~ table_name ~ "' not found in models/sources/sources.yml"
      ) }}
    {% endif %}
    {% set src = matches[0] %}
    {% set volume_path = src.config.meta.get("volume_path") if (src.config is defined and src.config.meta is defined and src.config.meta) else src.meta.get("volume_path") %}
    {% if not volume_path %}
      {{ exceptions.raise_compiler_error(
          "read_volume_source: missing meta.volume_path for source '" ~ source_name ~ "." ~ table_name ~ "'"
      ) }}
    {% endif %}
    {% set fmt = (src.config.meta.get("file_format", "csv") if (src.config is defined and src.config.meta is defined and src.config.meta) else src.meta.get("file_format", "csv")) %}
    read_files(
      '{{ volume_path }}',
      format => '{{ fmt }}'
      {% if fmt == 'csv' %}, header => true{% endif %}
    )
  {% else %}
    read_files('placeholder')
  {% endif %}
{% endmacro %}
