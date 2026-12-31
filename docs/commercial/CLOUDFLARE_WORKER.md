# Cloudflare Worker deployment

The Catalog Explorer landing page and public Worker API live in `worker/` and read Gold exports plus `catalog/manifest.json` directly from the R2 bucket `eu-data-lake`.

Worker name: `eu-data-api`  
R2 binding: `DATA_LAKE` → `eu-data-lake`  
Cloudflare account: `eb7ea7896986c41d3abab3d6ecef364d`

Public hosts: `https://api.europaposten.dk` and `https://api.theeuropost.eu`. Guide links use the request host.

## Lake keys the Worker reads

The daily pipeline writes:

| Key | Content |
|---|---|
| `exports/<mart>.json` / `.csv` / `.parquet` | Serving copies of Gold marts |
| `gold/<mart>.json` / `.parquet` | Alternate serving copies |
| `gold/<mart>/` | Delta tables used by Databricks / Delta Sharing |
| `exports/europaposten/news_signals.md` | Daily editorial markdown |
| `catalog/manifest.json` | Unity Catalog-style manifest for bronze, silver and gold |
| `catalog/ontology.json` | Ontology summary for Gold dimensions |
| `catalog/datapackage.json` | Frictionless Data Package for Gold tables |
| `status/source_status.json` | Per-source health after the daily run |

Marts: `eu_macro_panel`, `eu_parliament_votes`, `eu_energy_flows`, `ted_dk_eu_tenders`, `ted_procurement_summary`, `eu_lobby_register_summary`, `eu_sanctions_summary`, `news_signals`, `dim_country`, `dim_organization`, `bridge_org_signals`.

## Local run

```bash
cd worker
npm ci
npx wrangler dev
```

`wrangler dev` uses a local R2 simulation unless you enable remote bindings. Unit tests mock the bucket and do not need Cloudflare credentials.

```bash
cd worker
npm test
```

## Deploy

```bash
cd worker
npx wrangler deploy
```

GitHub Actions workflow `.github/workflows/deploy-worker.yml` runs Worker tests on every push and pull request. On `main`, it runs `wrangler deploy` only when `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` repository secrets are set. If those secrets are missing, the deploy step is skipped.

## Custom domains

The live Worker is published at:

- `https://api.europaposten.dk/`
- `https://api.theeuropost.eu/`

To attach another domain on a zone in the same account:

1. Deploy the Worker.
2. In the Cloudflare dashboard open **Workers & Pages → eu-data-api → Settings → Domains & Routes**.
3. Add the custom domain and wait for the certificate.

Alternatively:

```bash
npx wrangler domains add api.europaposten.dk
```

## Public access

- `GET /`, `GET /docs`, `GET /llms.txt`, `GET /llms-full.txt`, `GET /for-ai`, `GET /for-ai.json`, `GET /for-ai.txt`, `GET /v1/health`, `GET /v1/catalog`, `GET /v1/ontology`, `GET /v1/datapackage.json`, `GET /v1/marts/:name` and `GET /v1/signals/latest` are open.
- `GET /pricing` returns `301` to `/docs`.
- `GET /docs` is the Open API & Data Docs page.
- `GET /v1/marts/:name?preview=true` is capped at 20 rows for Catalog Explorer.
- Default mart pages return up to 1000 rows per request.
- No API key is required.
