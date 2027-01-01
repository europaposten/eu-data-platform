# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- New Gold marts `eu_tobacco_measures`, `eu_indonesia_agreements` and `eu_indonesia_tariff_lines` on both API domains, built from editorial seeds under the license `EP-COMPILED-EDITORIAL`. `eu_tobacco_measures` holds EU-27 and UK tobacco and nicotine measures (europaposten#553). `eu_indonesia_agreements` and `eu_indonesia_tariff_lines` hold the EU-Indonesia CEPA and IPA dates, European Parliament consent votes and tariff figures (europaposten#556).
- New sources `ep_tobacco_measures` and `ep_indonesia_agreements` in `contracts/source_registry.yml`, both with `license_id: EP-COMPILED-EDITORIAL` and `commercial_reuse: true`.
- Short and full site guides at `/llms.txt`, `/llms-full.txt`, `/for-ai`, `/for-ai.json` and `/for-ai.txt` on `api.europaposten.dk` and `api.theeuropost.eu`.
- Public OpenAPI 3.1 specification served at `GET /openapi.json` on `api.europaposten.dk`.
- RFC 9116 `/.well-known/security.txt` endpoint and repository `SECURITY.md`.
- Hardened HTTP security headers (`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`) on all Worker responses.
- Full REUSE 3.3 compliance (`REUSE.toml`, `LICENSES/Apache-2.0.txt`, and automated `reuse` CI workflow).
- Standard open-source governance and operational documentation: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `ROADMAP.md`, `docs/SELF_HOSTING.md`, `docs/PRIVACY.md`, and `docs/ACCESSIBILITY.md`.
- Complete packaging metadata (`license`, `authors`, `project.urls`) in `pyproject.toml`.

### Changed

- Daily runs keep the last stored Bronze/Silver data when one upstream source is down, publish Gold, and write a per-source health report. Publication is no longer blocked by `dbt source freshness` alone.

## [0.3.0] - 2026-12-27

### Added

- Public open-source release under Apache-2.0.
- Medallion Delta Lake pipeline (Bronze / Silver / Gold) with Dagster and dbt-duckdb.
- Connectors for Eurostat, ECB, Danmarks Statistik, European Parliament Open Data, EEA, OECD, ENTSO-E, TED, EU Transparency Register and EU Financial Sanctions.
- Lightweight EU ontology (`dim_country`, `dim_organization`, `bridge_org_signals`) and Frictionless Data Package export (`/v1/datapackage.json`).
- Public Cloudflare Worker serving the Catalog Explorer (`/`), API documentation (`/docs`), and open JSON/CSV Gold mart endpoints (`/v1/marts/{mart}`).
- Automated license circuit-breaker dbt tests for upstream attribution and reuse exclusions.
