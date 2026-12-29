# Roadmap

This roadmap outlines the planned technical milestones for `eu-data-platform` as an open European public-data commons.

## Milestone 1: Expanded European public-data connectors

- Add 4–5 additional official European public-data sources to the Bronze / Silver / Gold medallion architecture (e.g. EU Cohesion / Open Data Portal, Council of the EU voting records, EUR-Lex legislative metadata, EBA / ESMA public registers, or national statistical portals).
- Enforce per-source license rules, SPDX/upstream attribution stamps (`_license_id`, `_source_attribution`), and deterministic offline fixture tests for every new connector.
- Extend `dim_organization` and `bridge_org_signals` where new sources publish entity identifiers.

## Milestone 2: Standardised Frictionless & DCAT-AP Parquet exports

- Publish standardised Parquet exports alongside JSON and CSV with complete Frictionless Data Package (`datapackage.json`) and DCAT-AP 3.0 catalog metadata (`dcat.jsonld`).
- Include machine-readable SPDX license expressions, provenance timestamps, SHA-256 checksums and flow-down indicators for every dataset and distribution.
- Add automated schema and metadata validation in CI.

## Milestone 3: Turnkey self-hosting, reproducible packaging & documentation

- Provide end-to-end self-hosting deployment templates (local disk, Docker Compose, S3/R2-compatible object storage, and standalone static mirror) without vendor lock-in.
- Improve reproducible packaging (locked builds, versioned releases, container image verification) and complete developer, operator and accessibility documentation.
