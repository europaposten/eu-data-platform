# eu-data-platform

Open-source European public-data lakehouse and open-data commons. The platform ingests official statistics and registers into Delta Lake Bronze/Silver/Gold tables, transforms them with dbt, orchestrates daily runs with Dagster, and publishes an open REST API plus a Catalog Explorer.

Live public API: [https://api.europaposten.dk](https://api.europaposten.dk) and [https://api.theeuropost.eu](https://api.theeuropost.eu)  
Docs: [https://api.europaposten.dk/docs](https://api.europaposten.dk/docs)  
Short guide: [https://api.europaposten.dk/llms.txt](https://api.europaposten.dk/llms.txt)

Gold marts, ontology dimensions and catalog tables are open-access. No API key is required.

## Architecture

```text
Official APIs / fixtures
        │
        ▼
   Bronze Delta          raw payloads + ingest metadata
        │
        ▼
   Silver Delta          typed rows, ISO geography, license stamps
        │
        ▼
   dbt Gold              marts + dim_country + dim_organization + bridge_org_signals
        │
        ├── catalog/manifest.json
        ├── catalog/ontology.json
        ├── catalog/datapackage.json
        └── Cloudflare Worker  https://api.europaposten.dk
                               https://api.theeuropost.eu
```

- **Bronze** lands unmodified publisher payloads.
- **Silver** normalises schemas and writes `_license_id`, `_source_attribution` and reuse flags.
- **Gold** publishes reusable marts and a lightweight EU ontology.
- **Worker** serves the Catalog Explorer, `/docs`, and the open JSON/CSV API from Cloudflare R2.

## Quickstart

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env
uv sync --extra dev
uv run python scripts/build_fixtures.py
uv run eu-data run --mode fixture
uv run pytest -m "not live"
uv run dbt test --project-dir dbt_project --profiles-dir dbt_project
```

`eu-data run` loads fixtures, writes Bronze and Silver as Delta, runs `dbt build` and `dbt source freshness`, and publishes Gold when the dbt build succeeds. `dbt source freshness` records per-source health and does not block publication of healthy sources. The run fails after publication if every source failed, or if a source is persistently stale beyond its per-source fail threshold (`contracts/source_registry.yml` `update_cadence`: daily 7 days, monthly 90 days, quarterly 270 days, annual 365 days). A source that is only past its warning threshold (daily 2 days, monthly 7 days, quarterly 30 days, annual 90 days) is marked `stale` with severity `warning` in ingest status and API health, but the run stays green after Gold is published. Static exports land in `data/export/`. Local catalog files land next to the warehouse. The lake copies are `catalog/manifest.json`, `catalog/ontology.json` and `catalog/datapackage.json`.

Local API:

```bash
uv run uvicorn eu_data_platform.api.main:app --port 8000
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/v1/catalog
curl http://127.0.0.1:8000/v1/ontology
curl http://127.0.0.1:8000/v1/datapackage.json
curl "http://127.0.0.1:8000/v1/marts/eu_macro_panel?country=DK&limit=20&format=json"
curl "http://127.0.0.1:8000/v1/marts/dim_country?country=DK&limit=5"
curl "http://127.0.0.1:8000/v1/signals/latest"
```

FastAPI OpenAPI lives at `/docs` and `/openapi.json` on the local server. The public Worker serves human-readable open-data documentation at `/docs` and redirects `/pricing` to `/docs`.

Optional live smoke tests against the public upstream APIs:

```bash
EU_DATA_LIVE_SMOKE=1 uv run pytest -m live
```

Live pipeline run:

```bash
uv run eu-data run --mode live
```

Live mode writes a per-source status report to `data/warehouse/ingest_status.json`. HTTP calls retry with exponential backoff and timeouts. One flaky upstream source is isolated: the failure is recorded and the rest of the run continues when other sources landed. Danmarks Statistik is fetched with `POST` JSON against `https://api.statbank.dk/v1/data`. If `ENTSOE_API_TOKEN` is missing, ENTSO-E is skipped with a warning.

Dagster locally:

```bash
export PYTHONPATH=src:.
uv run dagster dev -m dagster_app.definitions
```

Worker locally:

```bash
cd worker
npm ci
npm test
npm run typecheck
```

## Ontology and license package

`GET /v1/ontology` describes the shared Gold dimensions:

- `dim_country` maps ISO-2, ISO-3, Eurostat geo, NUTS-0 and ENTSO-E EIC area codes.
- `dim_organization` resolves organisations across the EU Transparency Register, TED buyers and EU sanctions with deterministic normalised-name matching, explicit confidence and source provenance. Fuzzy over-merging is not used.
- `bridge_org_signals` links resolved organisations to lobby spend, TED tenders and sanctions listings where those matches exist.

Example:

```bash
curl "https://api.europaposten.dk/v1/ontology"
curl "https://api.europaposten.dk/v1/marts/dim_organization?country=DK&limit=20"
```

`GET /v1/datapackage.json` returns a Frictionless Data Package for every Gold table, including schema fields, upstream sources, `_license_id`, `_source_attribution` and non-commercial exclusion flags such as ENTSO-E day-ahead prices (`A44` / article 12.1.d).

```bash
curl "https://api.europaposten.dk/v1/datapackage.json"
```

## Sources and licenses

| Source | Reuse | Technical rule |
|---|---|---|
| Eurostat | Yes, with exceptions | Gold keeps EU-27, EFTA, candidate countries and EU aggregates. CH/LI trade data and Austrian 8-digit CN data stay out. Attribution includes dataset code, DOI and access date. |
| ECB Data Portal | Yes | Raw figures are unchanged. Derived changes live in `obs_value_derived`. Attribution is exactly `Source: ECB statistics.` |
| Danmarks Statistik | Yes | Attribution is `StatBank.dk/<table>`. Own calculations are labelled separately. |
| European Parliament Open Data | Yes | Primary source for MEPs and votes. HowTheyVote.eu is not used because ODbL is share-alike. |
| EEA | Yes, CC BY 4.0 | GHG totals, PM10 air quality and renewable energy. Attribution names EEA and CC BY 4.0. |
| OECD Data Explorer | Yes, with flow-down | SDMX indicators for CPI, unemployment and GDP. Citation follows `OECD (year), dataset, source, DOI/URL, accessed date`. `_flow_down_required = true` on every OECD row. |
| ENTSO-E Transparency | CC BY 4.0 list only | Physical flows (12.1.g), day-ahead load forecasts (6.1.b) and imbalance prices (17.1.g). Day-ahead electricity prices (Art. 12.1.d / A44) never enter published Gold tables. MD, TR, exempt UA points, BritNed, IFA and Nemo Link are filtered in Silver. |
| TED | Yes | Public Search API v3, no key. Recent EU and Danish procurement notices. |
| EU Transparency Register | Yes | Official XML extract of registered organisations, lobby spend, FTEs and EP accreditations. |
| EU Financial Sanctions | Yes | Official FSF now requires EU Login. The live connector falls back to the EU Sanctions Map API. |

Silver keeps every row and sets `_is_commercial_eligible`, `_source_attribution` and `_license_id`. Gold marts published to the API, exports and Delta Sharing keep rows that pass the upstream reuse rules (`WHERE _is_commercial_eligible = true`).

Platform source code is licensed under [Apache-2.0](LICENSE) and complies with [REUSE 3.3](REUSE.toml). Data remain under the upstream open-data licenses above.

## Upgrade path

Python transformations and dbt SQL stay the same.

1. **Cloudflare R2.** Set:
   - `EU_DATA_STORAGE=s3`
   - `EU_DATA_LAKE_URI=s3://eu-data-lake`
   - `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`
   Delta tables then write to `s3://`.
2. **Hetzner.** Build the image and run `docker compose up -d`. Postgres, Dagster webserver, daemon and API are ready. The same image can run on Cloudflare Containers. Put the Dagster UI behind Cloudflare Access or Tailscale. Enable the Caddy `edge` profile and the Delta Sharing `sharing` profile when a domain and R2 keys exist. Copy `sharing/delta-sharing-server.yaml.example` to `sharing/delta-sharing-server.yaml` and point Gold tables at `s3://eu-data-lake/gold/...`.
3. **Databricks.** Register the same Delta tables in Unity Catalog. Switch the dbt target to `databricks` in `dbt_project/profiles.yml` (`DBT_TARGET=databricks`). Models use `source()` and `ref()` and standard SQL.

GitHub Actions runs offline tests on pull requests. The daily `schedule` / `workflow_dispatch` run uses live mode against R2 when R2 secrets are set, and otherwise falls back to fixture validation.

## Repository

```text
contracts/           license registry
src/eu_data_platform ingestion, Silver, storage, export, API
dagster_app/         Dagster assets and daily schedule
dbt_project/         Gold models, ontology dimensions and circuit-breaker tests
api/                 ASGI entrypoint
sharing/             Delta Sharing template for R2
docs/commercial/     catalog, Databricks, ENTSO-E and Worker notes
worker/              Cloudflare Worker for Catalog Explorer and the live R2 API
.github/workflows/   offline CI, daily Dagster run and Worker deploy
```

## API

Public Worker (`https://api.europaposten.dk` and `https://api.theeuropost.eu`):

- `GET /` Catalog Explorer
- `GET /docs` Open API & Data Docs
- `GET /pricing` → `301` to `/docs`
- `GET /llms.txt` short site guide
- `GET /llms-full.txt` full site guide
- `GET /for-ai` HTML guide
- `GET /for-ai.json` structured guide record
- `GET /for-ai.txt` plain-text guide record
- `GET /v1/health`
- `GET /v1/catalog`
- `GET /v1/ontology`
- `GET /v1/datapackage.json`
- `GET /v1/marts/{mart}` (`country`, `format=csv|json`, `limit` max 1000, `offset`, `preview=true` capped at 20 rows)
- `GET /v1/signals/latest`
- `GET /openapi.json` OpenAPI 3.1 specification
- `GET /.well-known/security.txt` RFC 9116 vulnerability disclosure

Published Gold tables: `eu_macro_panel`, `eu_parliament_votes`, `eu_energy_flows`, `ted_dk_eu_tenders`, `ted_procurement_summary`, `eu_lobby_register_summary`, `eu_sanctions_summary`, `eu_tobacco_measures`, `eu_indonesia_agreements`, `eu_indonesia_tariff_lines`, `news_signals`, `dim_country`, `dim_organization`, `bridge_org_signals`.

Local FastAPI also serves `/health`, `/v1/datasets`, `/v1/charts/{chart_id}` and `/v1/signals`. Data responses carry `X-Data-License` and `X-Flow-Down-Required`.

## Cloudflare Worker

`worker/` is the public open-data surface: Catalog Explorer at `/`, documentation at `/docs`, and a live catalog plus mart API read directly from the R2 bucket `eu-data-lake`. The pipeline writes `catalog/manifest.json` with bronze, silver and gold tables, columns, lineage and 20 sample rows, plus ontology and datapackage artifacts.

```bash
cd worker
npm ci
npm test
npx wrangler deploy
```

Example: `GET /v1/marts/eu_macro_panel?country=DK&limit=100&format=json`. Catalog Explorer previews use `preview=true` (max 20 rows).

Deploy from GitHub Actions requires secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`. Custom domain and R2 keys are documented in `docs/commercial/CLOUDFLARE_WORKER.md`. When `EU_DATA_STORAGE=s3`, the pipeline also uploads `exports/<mart>.json|csv|parquet` and `gold/<mart>.json|parquet`, so the Worker can serve live Gold without reading the Delta log.

## Tests

CI runs offline on deterministic fixtures. Live calls are marked `live` and skipped unless `EU_DATA_LIVE_SMOKE=1`. License-filter tests prove that ENTSO-E day-ahead prices and excluded countries or interconnectors do not reach published Gold tables. Connector unit tests parse mocked fixtures without calling live APIs.

## Governance and documentation

- [Self-Hosting Guide](docs/SELF_HOSTING.md)
- [Privacy](docs/PRIVACY.md)
- [Accessibility Statement](docs/ACCESSIBILITY.md)
- [Roadmap](ROADMAP.md)
- [Contributing](CONTRIBUTING.md)
- [Security Policy](SECURITY.md)
- [Code of Conduct](CODE_OF_CONDUCT.md)
- [Changelog](CHANGELOG.md)
