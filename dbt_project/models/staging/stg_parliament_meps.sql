select
    mep_id,
    full_name,
    family_name,
    given_name,
    country_code,
    political_group,
    _source_id,
    _dataset_code,
    _ingested_at,
    _source_attribution,
    _license_id,
    _is_commercial_eligible,
    _access_date
from {{ source('silver', 'parliament_meps') }}
