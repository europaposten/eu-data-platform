-- EU-Indonesia CEPA and IPA: lifecycle dates and European Parliament consent
-- per agreement, plus the shared 2025 trade figures for the relationship.
-- One row per agreement. entry_into_force stays null while only provisional
-- application has started (Council has not yet concluded the agreements).
--
-- The dataset is Europaposten's own compilation. No publisher text is
-- reproduced; sources are attributed below.

with seed as (
    select * from {{ ref('eu_indonesia_agreements_raw') }}
)

select
    upper(agreement_code) as agreement_code,
    agreement_name,
    cast(signed_on as date) as signed_on,
    cast(provisional_application_from as date) as provisional_application_from,
    try_cast(entry_into_force as date) as entry_into_force,
    cast(ep_consent_date as date) as ep_consent_date,
    cast(ep_votes_for as integer) as ep_votes_for,
    cast(ep_votes_against as integer) as ep_votes_against,
    cast(ep_votes_abstentions as integer) as ep_votes_abstentions,
    negotiations_start,
    cast(negotiations_concluded as date) as negotiations_concluded,
    cast(indonesia_leaves_gsp_on as date) as indonesia_leaves_gsp_on,
    status,
    cast(eu_exports_2025_eur_billion as double) as eu_exports_2025_eur_billion,
    cast(eu_imports_2025_eur_billion as double) as eu_imports_2025_eur_billion,
    cast(eu_investment_stock_eur_billion as double) as eu_investment_stock_eur_billion,
    nullif(note, '') as note,
    'ep_indonesia_agreements' as _source_id,
    'eu_indonesia_agreements_2027' as _dataset_code,
    'Europaposten editorial compilation of the EU-Indonesia CEPA and IPA, accessed 2027-01-01. Sources: European Commission Press Corner IP/26/2532, Council Decisions (EU) 2026/2585 and 2026/2587.' as _source_attribution,
    'EP-COMPILED-EDITORIAL' as _license_id,
    true as _is_commercial_eligible,
    cast('2027-01-01' as date) as _access_date
from seed
