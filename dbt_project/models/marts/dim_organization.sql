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
),
grouped as (
    select
        md5(normalized_name || '|' || coalesce(resolved_country, '')) as org_id,
        min(source_name) as canonical_name,
        normalized_name,
        resolved_country as country_code,
        string_agg(distinct source_id, ',' order by source_id) as source_ids,
        string_agg(distinct source_record_id, ',' order by source_record_id) as source_record_ids,
        max(case when source_id = 'transparency_register' then source_record_id end) as transparency_organisation_id,
        count(*) filter (where source_id = 'ted') as ted_notice_count,
        count(*) filter (where source_id = 'eu_sanctions') as sanctions_listing_count,
        max(metric_value) filter (where source_id = 'transparency_register') as lobby_spend_eur,
        count(distinct source_id) as source_count,
        bool_and(country_code is not null) as all_records_have_country,
        string_agg(distinct _source_attribution, ' | ' order by _source_attribution) as _source_attribution,
        string_agg(distinct _license_id, ',' order by _license_id) as _license_id,
        bool_and(_is_commercial_eligible) as _is_commercial_eligible,
        max(_access_date) as _access_date
    from resolved
    group by normalized_name, resolved_country
)
select
    org_id,
    canonical_name,
    normalized_name,
    country_code,
    source_ids,
    source_record_ids,
    transparency_organisation_id,
    ted_notice_count,
    sanctions_listing_count,
    lobby_spend_eur,
    source_count,
    case
        when source_count = 1 then 1.0
        when all_records_have_country then 0.95
        else 0.80
    end as match_confidence,
    case
        when source_count = 1 then 'single_source'
        when all_records_have_country then 'normalized_name_and_country'
        else 'normalized_name_missing_country'
    end as match_method,
    source_ids as source_provenance,
    sanctions_listing_count > 0 as is_sanctioned,
    ted_notice_count > 0 as has_ted_notices,
    lobby_spend_eur is not null as has_lobby_registration,
    'eu_data_platform' as _source_id,
    'dim_organization' as _dataset_code,
    current_timestamp as _ingested_at,
    _source_attribution,
    _license_id,
    _is_commercial_eligible,
    _access_date
from grouped
