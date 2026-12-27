{% macro normalize_org_name(column) -%}
nullif(
    trim(
        regexp_replace(
            regexp_replace(
                regexp_replace(lower(coalesce({{ column }}, '')), '[^a-z0-9]+', ' ', 'g'),
                '\\s+',
                ' ',
                'g'
            ),
            ' (incorporated|corporation|company|limited|llc|ltd|inc|corp|plc|gmbh|aps|asa|spa|sarl|sas|oyj|oy|ab|nv|bv|ag|sa|as)$',
            '',
            'g'
        )
    ),
    ''
)
{%- endmacro %}
