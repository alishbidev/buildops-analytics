{# "202609" becomes 2026-09-01. #}
{% macro month_start(column) -%}
    try_cast(left({{ column }}, 4) || '-' || substring({{ column }}, 5, 2) || '-01' as date)
{%- endmacro %}

{% macro to_day(column) -%}
    cast(try_cast({{ column }} as timestamp) as date)
{%- endmacro %}

{% macro to_dollars(column) -%}
    try_cast({{ column }} as numeric(18, 2))
{%- endmacro %}

{# "(On-hold)" and "On Hold" are written in one way: "on-hold". #}
{% macro clean_phase(column) -%}
    replace(replace(lower(trim({{ column }}, ' ()')), 'on hold', 'on-hold'), 'closeout', 'close-out')
{%- endmacro %}
