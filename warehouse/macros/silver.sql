{% macro silver(table) -%}
  {%- set root = env_var('FLIGHTOPS_DATA', '../data') ~ '/lake/' -%}
  {%- if env_var('TABLE_FORMAT', 'iceberg') == 'iceberg' -%}
    iceberg_scan('{{ root }}iceberg/silver/{{ table }}')
  {%- else -%}
    read_parquet('{{ root }}parquet/silver/{{ table }}/*/*/*.parquet', hive_partitioning = true)
  {%- endif -%}
{%- endmacro %}
