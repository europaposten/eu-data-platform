with orgs as (
    select *
    from {{ ref('stg_lobby_organisations') }}
    where _is_commercial_eligible = true
),
ranked as (
    select
        *,
        rank() over (
            order by
                case
                    when lobby_spend_eur between 0 and 50000000 then lobby_spend_eur
                    else null
                end desc nulls last
        ) as spend_rank,
        rank() over (
            partition by country_code
            order by
                case
                    when lobby_spend_eur between 0 and 50000000 then lobby_spend_eur
                    else null
                end desc nulls last
        ) as country_spend_rank
    from orgs
)
select
    organisation_id,
    name,
    acronym,
    country,
    country_code,
    city,
    category,
    interest_represented,
    lobby_spend_eur,
    currency,
    members_fte,
    ep_accredited_persons,
    registration_date,
    last_update_date,
    website,
    spend_rank,
    country_spend_rank,
    country_code = 'DK' as is_danish,
    spend_rank <= 25 as is_top_eu_spender,
    _source_id,
    _dataset_code,
    _ingested_at,
    _source_attribution,
    _license_id,
    _is_commercial_eligible,
    _access_date
from ranked
