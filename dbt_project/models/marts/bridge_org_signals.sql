with records as (
    select * from {{ ref('int_org_source_records') }}
),
name_countries as (
    select
        normalized_name,
        count(distinct country_code) as country_count,
        min(country_code) as sole_country
    from records
    where country_code is not null
    group by normalized_name
),
resolved as (
    select
        r.*,
        case
            when r.country_code is not null then r.country_code
            when nc.country_count = 1 then nc.sole_country
            else null
        end as resolved_country
    from records r
    left join name_countries nc
        on r.normalized_name = nc.normalized_name
)
select
    md5(r.normalized_name || '|' || coalesce(r.resolved_country, '')) as org_id,
    r.source_id,
    r.source_record_id,
    r.source_name,
    r.normalized_name,
    r.resolved_country as country_code,
    r.entity_kind,
    case
        when r.source_id = 'transparency_register' then 'lobby_spend'
        when r.source_id = 'ted' then 'ted_tender'
        else 'sanctions_listing'
    end as signal_type,
    r.metric_value,
    r.notice_id,
    r.programme,
    o.match_confidence,
    o.match_method,
    r._source_attribution,
    r._license_id,
    r._is_commercial_eligible,
    r._access_date,
    'eu_data_platform' as _source_id,
    'bridge_org_signals' as _dataset_code,
    current_timestamp as _ingested_at
from resolved r
inner join {{ ref('dim_organization') }} o
    on o.org_id = md5(r.normalized_name || '|' || coalesce(r.resolved_country, ''))
