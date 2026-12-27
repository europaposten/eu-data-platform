with votes as (
    select *
    from {{ ref('stg_parliament_votes') }}
    where _is_commercial_eligible = true
),
member_votes as (
    select *
    from {{ ref('stg_parliament_member_votes') }}
    where _is_commercial_eligible = true
),
meps as (
    select *
    from {{ ref('stg_parliament_meps') }}
    where _is_commercial_eligible = true
),
dk_votes as (
    select
        mv.vote_id,
        sum(case when mv.position = 'FOR' then 1 else 0 end) as dk_votes_for,
        sum(case when mv.position = 'AGAINST' then 1 else 0 end) as dk_votes_against,
        sum(case when mv.position = 'ABSTAIN' then 1 else 0 end) as dk_votes_abstain,
        count(*) as dk_votes_cast
    from member_votes mv
    inner join meps m
        on m.mep_id = mv.mep_id
    where m.country_code = 'DK'
    group by mv.vote_id
),
group_majority as (
    select
        mv.vote_id,
        m.political_group,
        mv.position,
        count(*) as position_count,
        rank() over (
            partition by mv.vote_id, m.political_group
            order by count(*) desc
        ) as position_rank
    from member_votes mv
    inner join meps m
        on m.mep_id = mv.mep_id
    group by mv.vote_id, m.political_group, mv.position
),
dk_discipline as (
    select
        mv.vote_id,
        avg(
            case
                when mv.position = gm.position then 1.0
                else 0.0
            end
        ) as dk_party_discipline
    from member_votes mv
    inner join meps m
        on m.mep_id = mv.mep_id
    inner join group_majority gm
        on gm.vote_id = mv.vote_id
        and gm.political_group = m.political_group
        and gm.position_rank = 1
    where m.country_code = 'DK'
    group by mv.vote_id
)
select
    v.vote_id,
    v.sitting_id,
    v.vote_date,
    v.title,
    v.decision_method,
    v.decision_outcome,
    v.votes_for,
    v.votes_against,
    v.votes_abstain,
    v.is_roll_call,
    coalesce(d.dk_votes_for, 0) as dk_votes_for,
    coalesce(d.dk_votes_against, 0) as dk_votes_against,
    coalesce(d.dk_votes_abstain, 0) as dk_votes_abstain,
    coalesce(d.dk_votes_cast, 0) as dk_votes_cast,
    p.dk_party_discipline,
    v._source_id,
    v._dataset_code,
    v._ingested_at,
    v._source_attribution,
    v._license_id,
    v._is_commercial_eligible,
    v._access_date
from votes v
left join dk_votes d
    on d.vote_id = v.vote_id
left join dk_discipline p
    on p.vote_id = v.vote_id
