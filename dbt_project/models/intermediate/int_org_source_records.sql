with lobby as (
    select
        'transparency_register' as source_id,
        organisation_id as source_record_id,
        name as source_name,
        country_code,
        'organisation' as entity_kind,
        lobby_spend_eur as metric_value,
        cast(null as varchar) as notice_id,
        cast(null as varchar) as programme,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _access_date
    from {{ ref('stg_lobby_organisations') }}
    where _is_commercial_eligible = true
      and name is not null
),
ted as (
    select
        'ted' as source_id,
        notice_id as source_record_id,
        buyer_name as source_name,
        geo_iso2 as country_code,
        'buyer' as entity_kind,
        estimated_value as metric_value,
        notice_id,
        cast(null as varchar) as programme,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _access_date
    from {{ ref('stg_ted_notices') }}
    where _is_commercial_eligible = true
      and buyer_name is not null
      and buyer_name <> ''
),
sanctions as (
    select
        'eu_sanctions' as source_id,
        entity_id as source_record_id,
        coalesce(nullif(full_name, ''), name) as source_name,
        cast(null as varchar) as country_code,
        entity_type as entity_kind,
        cast(null as double) as metric_value,
        cast(null as varchar) as notice_id,
        programme,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _access_date
    from {{ ref('stg_sanctions_entities') }}
    where _is_commercial_eligible = true
      and name is not null
)
select
    source_id,
    source_record_id,
    source_name,
    nullif(upper(trim(country_code)), '') as country_code,
    entity_kind,
    metric_value,
    notice_id,
    programme,
    {{ normalize_org_name('source_name') }} as normalized_name,
    _source_attribution,
    _license_id,
    _is_commercial_eligible,
    _access_date
from (
    select * from lobby
    union all
    select * from ted
    union all
    select * from sanctions
) as source_records
where {{ normalize_org_name('source_name') }} is not null
  and length({{ normalize_org_name('source_name') }}) >= 3
