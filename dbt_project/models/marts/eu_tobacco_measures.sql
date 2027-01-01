-- Tobacco and nicotine measures per country: statutory minimum age, plain
-- packaging, vape flavour bans, retail display bans and generational sales
-- bans. The United Kingdom row carries only the generational sales ban
-- (Tobacco and Vapes Act 2026); its other measures are not recorded in this
-- dataset, so those columns stay null for GB.
--
-- Values: yes / no / partly. The dataset is Europaposten's own compilation of
-- legal status. No publisher text is reproduced; sources are attributed below.

with seed as (
    select * from {{ ref('eu_tobacco_measures_raw') }}
)

select
    upper(country_code) as country_code,
    country_name,
    region,
    region = 'eu27' as is_eu27,
    age_limit,
    plain_packaging,
    vape_flavour_ban,
    display_ban,
    generational_ban,
    cast(generational_cutoff as date) as generational_cutoff,
    cast(in_force_from as date) as in_force_from,
    nullif(note, '') as note,
    'ep_tobacco_measures' as _source_id,
    'eu_tobacco_measures_2027' as _dataset_code,
    'Europaposten editorial compilation of legal status, accessed 2027-01-01. Sources: GOV.UK, WHO country profiles, Council of the EU note ST 16743/26 and national authorities.' as _source_attribution,
    'EP-COMPILED-EDITORIAL' as _license_id,
    true as _is_commercial_eligible,
    cast('2027-01-01' as date) as _access_date
from seed
