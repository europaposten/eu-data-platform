# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- New Gold marts `eu_tobacco_measures`, `eu_indonesia_agreements` and `eu_indonesia_tariff_lines` on both API domains, built from editorial seeds under the license `EP-COMPILED-EDITORIAL`. `eu_tobacco_measures` holds EU-27 and UK tobacco and nicotine measures (europaposten#553). `eu_indonesia_agreements` and `eu_indonesia_tariff_lines` hold the EU-Indonesia CEPA and IPA dates, European Parliament consent votes and tariff figures (europaposten#556).
- New sources `ep_tobacco_measures` and `ep_indonesia_agreements` in `contracts/source_registry.yml`, both with `license_id: EP-COMPILED-EDITORIAL` and `commercial_reuse: true`.
- Central-bank policy/deposit rates for the ECB and the six non-euro EU countries (DK, SE, CZ, PL, HU, RO) as dataset `national_policy_rates` in `eu_macro_panel`, daily from 2026-01-01, with `country_code`, `central_bank`, `rate_type`, `value_pct`, `valid_from` and per-row `source_url`. The full series is 2,548 rows for 2026, so page with `country=DK` or `offset` (max 1,000 rows per call).
- Mart filters `dataset_code`, `indicator` and `source_id` on `/v1/marts/{mart}` in both the Worker and the Python API. `country_code` joined `geo_columns` for `eu_macro_panel`, so `?country=DK` (alias for `geo`) now also matches rows whose geography comes from `geo_iso2`.
- Short and full site guides at `/llms.txt`, `/llms-full.txt`, `/for-ai`, `/for-ai.json` and `/for-ai.txt` on `api.europaposten.dk` and `api.theeuropost.eu`.
- Public OpenAPI 3.1 specification served at `GET /openapi.json` on `api.europaposten.dk`.
- RFC 9116 `/.well-known/security.txt` endpoint and repository `SECURITY.md`.
- Hardened HTTP security headers (`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`) on all Worker responses.
- Full REUSE 3.3 compliance (`REUSE.toml`, `LICENSES/Apache-2.0.txt`, and automated `reuse` CI workflow).
- Standard open-source governance and operational documentation: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `ROADMAP.md`, `docs/SELF_HOSTING.md`, `docs/PRIVACY.md`, and `docs/ACCESSIBILITY.md`.
- Complete packaging metadata (`license`, `authors`, `project.urls`) in `pyproject.toml`.

### Changed

- Per-source stale policy instead of one global 7-day `STALE_FAIL_AFTER`. Each source has an `update_cadence` (daily, monthly, quarterly, annual) in `contracts/source_registry.yml`. A source just past its warning threshold is marked `stale` with severity `warning` in `ingest_status.json`, `source_status.json` and API `source_health`, while the run stays green after Gold is published. Only a persistent failure past the fail threshold raises `CircuitBreakerError` after publication. DST is monthly: a 9-day outage warns, and only more than 90 days fails (europaposten#563).

- **Breaking:** Eurostat `nrg_pc_204` (household electricity prices) now publishes eurocent per kWh instead of EUR per kWh: `obs_value` is multiplied by 100 and `unit_code` changed from `KWH` to `EUROCENT_PER_KWH` (Denmark 2026-S1: 0.2375 EUR/kWh is now 23.75). The `series_id` is unchanged, so existing consumers get new numbers instead of a new series name. The query also gained the `siec=E7000` filter.
- Daily runs keep the last stored Bronze/Silver data when one upstream source is down, publish Gold, and write a per-source health report. Publication is no longer blocked by `dbt source freshness` alone.

## [0.3.0] - 2026-12-27

### Added

- Public open-source release under Apache-2.0.
- Medallion Delta Lake pipeline (Bronze / Silver / Gold) with Dagster and dbt-duckdb.
- Connectors for Eurostat, ECB, Danmarks Statistik, European Parliament Open Data, EEA, OECD, ENTSO-E, TED, EU Transparency Register and EU Financial Sanctions.
- Lightweight EU ontology (`dim_country`, `dim_organization`, `bridge_org_signals`) and Frictionless Data Package export (`/v1/datapackage.json`).
- Public Cloudflare Worker serving the Catalog Explorer (`/`), API documentation (`/docs`), and open JSON/CSV Gold mart endpoints (`/v1/marts/{mart}`).
- Automated license circuit-breaker dbt tests for upstream attribution and reuse exclusions.
