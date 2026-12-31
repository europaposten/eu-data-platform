# Open access

EU Data Platform is an open European public-data commons. Catalog, Gold marts and news signals are available without an API key or paid plan.

Operating cost stays at **0 kr./md.** on GitHub Actions, local disk or Cloudflare R2 free tier. The same Gold Delta tables upgrade 1:1 to Hetzner and Databricks.

## What is open

- Gold marts: `eu_macro_panel`, `eu_parliament_votes`, `eu_energy_flows`, `ted_dk_eu_tenders`, `ted_procurement_summary`, `eu_lobby_register_summary`, `eu_sanctions_summary`, `news_signals`, `dim_country`, `dim_organization`, `bridge_org_signals`.
- Catalog Explorer covering 57 bronze, silver and gold tables.
- License headers on every data response: `X-Data-License` and `X-Flow-Down-Required`.
- OECD flow-down: redistributors must keep the OECD citation and pass the same terms downstream.
- Eurostat geo policy: EU-27, EFTA, candidate countries and EU aggregates. CH/LI trade and Austrian 8-digit CN rows stay out of Gold.
- ENTSO-E Art. 12.1.d day-ahead prices never enter Gold, the API or Delta Sharing.

## License compliance

The platform filters Silver into Gold with upstream reuse rules (`_is_commercial_eligible = true`) and dbt circuit-breaker tests. Published Gold tables contain only rows that passed those guards. Attribution strings required by Eurostat, ECB, Danmarks Statistik, EEA, OECD, the European Parliament and ENTSO-E travel with the rows.

Platform source code is Apache-2.0. Data remain under the upstream open-data licenses.

## Access

1. Open Catalog Explorer at `/`.
2. Read the open API docs at `/docs`.
3. Query `GET /v1/catalog`, `GET /v1/marts/{mart}` and `GET /v1/signals/latest` without credentials. The same API is served at `https://api.europaposten.dk` and `https://api.theeuropost.eu`.
4. Optional lakehouse access: `eu-data sharing generate-profile` and `docs/commercial/DATABRICKS_QUICKSTART.md`.
