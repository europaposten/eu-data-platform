select
    geo_iso2,
    buyer_country,
    cpv_division,
    count(*) as notice_count,
    count(*) filter (where is_danish) as danish_notice_count,
    sum(estimated_value) as estimated_value_sum,
    max(estimated_value) as estimated_value_max,
    max(publication_date) as latest_publication_date,
    max(_source_id) as _source_id,
    max(_dataset_code) as _dataset_code,
    max(_ingested_at) as _ingested_at,
    max(_source_attribution) as _source_attribution,
    max(_license_id) as _license_id,
    bool_and(_is_commercial_eligible) as _is_commercial_eligible,
    max(_access_date) as _access_date
from {{ ref('ted_dk_eu_tenders') }}
group by geo_iso2, buyer_country, cpv_division
