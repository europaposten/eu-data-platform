# Self-Hosting Guide

`eu-data-platform` is designed to run without vendor lock-in. Every component is open source and runs on local disk, any S3-compatible object store (MinIO, Ceph, Hetzner Object Storage, Cloudflare R2) or standard Docker hosts.

## 1. Local single-machine setup (zero external services)

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/europaposten/eu-data-platform.git
cd eu-data-platform
cp .env.example .env
uv sync --extra dev
```

Run an offline reproducible verification build using deterministic fixtures:

```bash
uv run python scripts/build_fixtures.py
uv run eu-data run --mode fixture
uv run pytest -m "not live"
uv run dbt test --project-dir dbt_project --profiles-dir dbt_project
```

Run against live upstream European public APIs:

```bash
uv run eu-data run --mode live
```

Start the local FastAPI server (includes interactive OpenAPI docs at `/docs` and `/openapi.json`):

```bash
uv run uvicorn eu_data_platform.api.main:app --host 127.0.0.1 --port 8000
```

## 2. Docker Compose deployment (self-hosted server)

`docker-compose.yml` runs PostgreSQL, the Dagster webserver and daemon, and the FastAPI server. Optional profiles add a Caddy reverse proxy (`--profile edge`) and a Delta Sharing server (`--profile sharing`).

```bash
cp .env.example .env
# Edit .env with your storage settings and optional ENTSOE_API_TOKEN
docker compose up -d
```

For HTTPS termination with Caddy:

```bash
docker compose --profile edge up -d
```

Place the Dagster UI behind a VPN or access proxy (such as WireGuard, Tailscale or Cloudflare Access) rather than exposing it directly to the public internet.

## 3. S3 / Cloudflare R2 + Worker deployment

To publish the read-only Gold tables and Catalog Explorer on Cloudflare Workers:

1. Configure S3-compatible storage in `.env`:
   - `EU_DATA_STORAGE=s3`
   - `EU_DATA_LAKE_URI=s3://<your-bucket>`
   - `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET`
2. Run `uv run eu-data run --mode live` to write Delta tables, local catalog files next to the warehouse, lake objects `catalog/manifest.json`, `catalog/ontology.json` and `catalog/datapackage.json`, and Gold exports.
3. Deploy the Worker:

```bash
cd worker
npm ci
npm test
npx wrangler deploy
```

See `docs/commercial/CLOUDFLARE_WORKER.md` for Worker binding details.
