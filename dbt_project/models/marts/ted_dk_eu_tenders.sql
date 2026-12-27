select
    notice_id,
    publication_date,
    buyer_country,
    geo_iso2,
    buyer_name,
    cpv_code,
    cpv_division,
    title,
    estimated_value,
    currency,
    notice_type,
    is_danish,
    _source_id,
    _dataset_code,
    _ingested_at,
    _source_attribution,
    _license_id,
    _is_commercial_eligible,
    _access_date
from {{ ref('stg_ted_notices') }}
where _is_commercial_eligible = true
