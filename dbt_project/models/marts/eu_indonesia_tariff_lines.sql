-- EU-Indonesia CEPA: share of tariff lines made duty-free, day one and in
-- the final state, per direction of trade. One row per direction.
--
-- The dataset is Europaposten's own compilation. No publisher text is
-- reproduced; sources are attributed below.

with seed as (
    select * from {{ ref('eu_indonesia_tariff_lines_raw') }}
)

select
    direction_code,
    removing_party,
    goods_origin,
    cast(duty_free_day_one_pct_lines as double) as duty_free_day_one_pct_lines,
    cast(duty_free_final_pct_lines as double) as duty_free_final_pct_lines,
    try_cast(eu_exporter_duty_saving_eur_million_per_year as double)
        as eu_exporter_duty_saving_eur_million_per_year,
    phase_in,
    nullif(note, '') as note,
    'ep_indonesia_agreements' as _source_id,
    'eu_indonesia_tariff_lines_2027' as _dataset_code,
    'Europaposten editorial compilation of the EU-Indonesia CEPA tariff schedule, accessed 2027-01-01. Sources: European Commission Press Corner IP/26/2532, Council Decision (EU) 2026/2585.' as _source_attribution,
    'EP-COMPILED-EDITORIAL' as _license_id,
    true as _is_commercial_eligible,
    cast('2027-01-01' as date) as _access_date
from seed
