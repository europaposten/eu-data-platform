select
    series_id,
    source_id,
    dataset_code,
    indicator,
    article,
    document_type,
    geo_code,
    geo_iso2,
    in_domain,
    out_domain,
    interconnector,
    period,
    period_start,
    period_end,
    frequency,
    unit_code,
    obs_value,
    data_item,
    _source_id,
    _dataset_code,
    _ingested_at,
    _source_attribution,
    _license_id,
    _is_commercial_eligible,
    _access_date
from {{ ref('stg_energy_observations') }}
where _is_commercial_eligible = true
  and article in ('6.1.b', '12.1.g', '17.1.g')
  and document_type <> 'A44'
  and article <> '12.1.d'
