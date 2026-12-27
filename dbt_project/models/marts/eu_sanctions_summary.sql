select
    programme,
    max(regime_title) as regime_title,
    entity_type,
    count(*) as listing_count,
    count(*) filter (
        where listed_on is not null
          and cast(listed_on as date) >= current_date - interval 90 day
    ) as recent_additions_90d,
    max(listed_on) as latest_listed_on,
    max(_source_id) as _source_id,
    max(_dataset_code) as _dataset_code,
    max(_ingested_at) as _ingested_at,
    max(_source_attribution) as _source_attribution,
    max(_license_id) as _license_id,
    bool_and(_is_commercial_eligible) as _is_commercial_eligible,
    max(_access_date) as _access_date
from {{ ref('stg_sanctions_entities') }}
where _is_commercial_eligible = true
group by programme, entity_type
