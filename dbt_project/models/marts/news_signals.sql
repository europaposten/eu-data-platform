with panel as (
    select *
    from {{ ref('eu_macro_panel') }}
    where source_id = 'eurostat'
),
members as (
    select geo_iso2
    from {{ ref('int_eu27_members') }}
),
latest_period as (
    select
        indicator,
        max(period_start) as period_start
    from panel
    inner join members
        on members.geo_iso2 = panel.geo_iso2
    group by indicator
),
ranked as (
    select
        panel.indicator,
        panel.geo_iso2,
        panel.geo_code,
        panel.period,
        panel.period_start,
        panel.obs_value,
        panel.unit_code,
        panel._source_attribution,
        panel._license_id,
        panel._is_commercial_eligible,
        panel._ingested_at,
        rank() over (
            partition by panel.indicator, panel.period_start
            order by panel.obs_value desc
        ) as rank_high,
        rank() over (
            partition by panel.indicator, panel.period_start
            order by panel.obs_value asc
        ) as rank_low,
        count(*) over (
            partition by panel.indicator, panel.period_start
        ) as n_countries
    from panel
    inner join members
        on members.geo_iso2 = panel.geo_iso2
    inner join latest_period
        on latest_period.indicator = panel.indicator
        and latest_period.period_start = panel.period_start
),
rank_signals as (
    select
        'rank-' || indicator || '-' || period as signal_id,
        'rank_extreme' as signal_type,
        geo_code,
        indicator,
        period,
        obs_value as metric_value,
        cast(n_countries as double) as comparison_value,
        case
            when rank_high = 1 then 'Danmark har den højeste værdi i EU for ' || indicator
            else 'Danmark har den laveste værdi i EU for ' || indicator
        end as headline_da,
        'high' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at as detected_at
    from ranked
    where geo_iso2 = 'DK'
      and n_countries >= 5
      and (rank_high = 1 or rank_low = 1)
),
monthly as (
    select
        series_id,
        geo_code,
        indicator,
        period,
        period_start,
        obs_value,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at,
        avg(obs_value) over (
            partition by series_id
            order by period_start
            rows between 12 preceding and 1 preceding
        ) as trailing_mean,
        stddev_samp(obs_value) over (
            partition by series_id
            order by period_start
            rows between 12 preceding and 1 preceding
        ) as trailing_std,
        count(obs_value) over (
            partition by series_id
            order by period_start
            rows between 12 preceding and 1 preceding
        ) as trailing_n
    from {{ ref('eu_macro_panel') }}
    where frequency = 'M'
      and geo_iso2 = 'DK'
),
latest_month as (
    select series_id, max(period_start) as period_start
    from monthly
    group by series_id
),
stddev_signals as (
    select
        'stddev-' || monthly.indicator || '-' || monthly.period as signal_id,
        'stddev_break' as signal_type,
        monthly.geo_code,
        monthly.indicator,
        monthly.period,
        monthly.obs_value as metric_value,
        monthly.trailing_mean as comparison_value,
        'Danmark afviger mere end 2 standardafvigelser fra 12-måneders gennemsnittet for ' || monthly.indicator as headline_da,
        'high' as severity,
        monthly._source_attribution,
        monthly._license_id,
        monthly._is_commercial_eligible,
        monthly._ingested_at as detected_at
    from monthly
    inner join latest_month
        on latest_month.series_id = monthly.series_id
        and latest_month.period_start = monthly.period_start
    where monthly.trailing_n >= 8
      and monthly.trailing_std is not null
      and monthly.trailing_std > 0
      and abs(monthly.obs_value - monthly.trailing_mean) > 2 * monthly.trailing_std
),
quarterly as (
    select
        geo_code,
        indicator,
        period,
        period_start,
        obs_value,
        obs_value - lag(obs_value) over (
            partition by series_id
            order by period_start
        ) as period_change,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at
    from {{ ref('eu_macro_panel') }}
    where frequency = 'Q'
      and geo_iso2 = 'DK'
      and indicator = 'gdp_quarterly_growth'
),
largest_shift as (
    select *
    from quarterly
    where period_change is not null
    order by abs(period_change) desc
    limit 1
),
shift_signals as (
    select
        'shift-' || indicator || '-' || period as signal_id,
        'quarterly_shift' as signal_type,
        geo_code,
        indicator,
        period,
        period_change as metric_value,
        obs_value as comparison_value,
        'Største kvartalsvise skift i dansk BNP-vækst faldt i ' || period as headline_da,
        'medium' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at as detected_at
    from largest_shift
),
revision_signals as (
    select
        'revision-' || indicator || '-' || geo_code || '-' || period as signal_id,
        'data_revision' as signal_type,
        geo_code,
        indicator,
        period,
        obs_value as metric_value,
        previous_obs_value as comparison_value,
        'Eurostat har revideret ' || indicator || ' for ' || geo_code || ' i ' || period as headline_da,
        'medium' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at as detected_at
    from {{ ref('eu_macro_panel') }}
    where previous_obs_value is not null
      and previous_obs_value <> obs_value
),
ted_dk_top as (
    select *
    from {{ ref('ted_dk_eu_tenders') }}
    where is_danish = true
    order by estimated_value desc nulls last, publication_date desc
    limit 1
),
ted_eu_top as (
    select *
    from {{ ref('ted_dk_eu_tenders') }}
    order by estimated_value desc nulls last, publication_date desc
    limit 1
),
ted_sector as (
    select
        cpv_division,
        sum(notice_count) as notice_count,
        max(_source_attribution) as _source_attribution,
        max(_license_id) as _license_id,
        bool_and(_is_commercial_eligible) as _is_commercial_eligible,
        max(_ingested_at) as detected_at,
        max(latest_publication_date) as period
    from {{ ref('ted_procurement_summary') }}
    group by cpv_division
    order by notice_count desc
    limit 1
),
ted_signals as (
    select
        'ted-dk-' || notice_id as signal_id,
        'ted_dk_tender' as signal_type,
        geo_iso2 as geo_code,
        'ted_estimated_value' as indicator,
        publication_date as period,
        estimated_value as metric_value,
        cast(null as double) as comparison_value,
        'Største nylige danske TED-udbud: ' || title as headline_da,
        'high' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at as detected_at
    from ted_dk_top
    union all
    select
        'ted-eu-' || notice_id as signal_id,
        'ted_high_value' as signal_type,
        geo_iso2 as geo_code,
        'ted_estimated_value' as indicator,
        publication_date as period,
        estimated_value as metric_value,
        cast(null as double) as comparison_value,
        'Største nylige EU-udbud på TED: ' || title as headline_da,
        'high' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at as detected_at
    from ted_eu_top
    union all
    select
        'ted-sector-' || cpv_division as signal_id,
        'ted_sector_spike' as signal_type,
        'EU' as geo_code,
        'ted_cpv_division' as indicator,
        period,
        cast(notice_count as double) as metric_value,
        cast(null as double) as comparison_value,
        'TED-sektor med flest nylige udbud: CPV-division ' || cpv_division as headline_da,
        'medium' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        detected_at
    from ted_sector
),
lobby_top as (
    select *
    from {{ ref('eu_lobby_register_summary') }}
    where lobby_spend_eur between 0 and 50000000
    order by lobby_spend_eur desc
    limit 1
),
lobby_dk as (
    select *
    from {{ ref('eu_lobby_register_summary') }}
    where is_danish = true
    order by lobby_spend_eur desc nulls last
    limit 1
),
lobby_signals as (
    select
        'lobby-top-' || organisation_id as signal_id,
        'lobby_top_spender' as signal_type,
        country_code as geo_code,
        'lobby_spend_eur' as indicator,
        coalesce(last_update_date, registration_date) as period,
        lobby_spend_eur as metric_value,
        members_fte as comparison_value,
        'Højeste registrerede EU-lobbyudgift: ' || name as headline_da,
        'high' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at as detected_at
    from lobby_top
    union all
    select
        'lobby-dk-' || organisation_id as signal_id,
        'lobby_dk_org' as signal_type,
        country_code as geo_code,
        'lobby_spend_eur' as indicator,
        coalesce(last_update_date, registration_date) as period,
        lobby_spend_eur as metric_value,
        members_fte as comparison_value,
        'Dansk organisation i EU-lobbyregistret: ' || name as headline_da,
        'medium' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        _ingested_at as detected_at
    from lobby_dk
),
sanctions_top as (
    select
        programme,
        sum(listing_count) as listing_count,
        sum(recent_additions_90d) as recent_additions_90d,
        max(latest_listed_on) as latest_listed_on,
        max(_source_attribution) as _source_attribution,
        max(_license_id) as _license_id,
        bool_and(_is_commercial_eligible) as _is_commercial_eligible,
        max(_ingested_at) as detected_at
    from {{ ref('eu_sanctions_summary') }}
    group by programme
    order by listing_count desc
    limit 1
),
sanctions_recent as (
    select
        programme,
        sum(recent_additions_90d) as recent_additions_90d,
        max(latest_listed_on) as latest_listed_on,
        max(_source_attribution) as _source_attribution,
        max(_license_id) as _license_id,
        bool_and(_is_commercial_eligible) as _is_commercial_eligible,
        max(_ingested_at) as detected_at
    from {{ ref('eu_sanctions_summary') }}
    group by programme
    order by recent_additions_90d desc, latest_listed_on desc
    limit 1
),
sanctions_signals as (
    select
        'sanctions-regime-' || programme as signal_id,
        'sanctions_regime' as signal_type,
        'EU' as geo_code,
        'sanctions_listings' as indicator,
        coalesce(latest_listed_on, cast(current_date as varchar)) as period,
        cast(listing_count as double) as metric_value,
        cast(recent_additions_90d as double) as comparison_value,
        'Største EU-sanktionsregime lige nu: ' || programme as headline_da,
        'high' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        detected_at
    from sanctions_top
    union all
    select
        'sanctions-recent-' || programme as signal_id,
        'sanctions_recent' as signal_type,
        'EU' as geo_code,
        'sanctions_recent_additions' as indicator,
        coalesce(latest_listed_on, cast(current_date as varchar)) as period,
        cast(recent_additions_90d as double) as metric_value,
        cast(null as double) as comparison_value,
        'Flest nye EU-sanktionsopførelser de seneste 90 dage: ' || programme as headline_da,
        'medium' as severity,
        _source_attribution,
        _license_id,
        _is_commercial_eligible,
        detected_at
    from sanctions_recent
)
select * from rank_signals
union all
select * from stddev_signals
union all
select * from shift_signals
union all
select * from revision_signals
union all
select * from ted_signals
union all
select * from lobby_signals
union all
select * from sanctions_signals
