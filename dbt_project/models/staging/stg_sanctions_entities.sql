select
    entity_id,
    name,
    full_name,
    entity_type,
    programme,
    regime_id,
    regime_title,
    listed_on,
    id_code,
    _source_id,
    _dataset_code,
    _ingested_at,
    _source_attribution,
    _license_id,
    _is_commercial_eligible,
    _access_date
from {{ source('silver', 'sanctions_entities') }}
