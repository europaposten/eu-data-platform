# Open data catalog

Gold marts contain only rows with `_is_commercial_eligible = true`. Silver keeps blocked rows for audit. The REST API and Delta Sharing expose Gold only.

## Sources

| Source | Status | License | Commercial reuse | Flow-down | Cadence | Geographic coverage |
|---|---|---|---|---|---|---|
| Eurostat | Active | EU-2011-833-EUROSTAT | Yes, with geo and trade exceptions | No | Daily pipeline; monthly/quarterly/annual series | EU-27, EFTA, candidates, EU aggregates |
| ECB Data Portal | Active | ESCB-REUSE | Yes; raw values unchanged | No | Daily | Euro area, DK for EUR/DKK |
| Danmarks Statistik | Active | DST-FREE-REUSE | Yes | No | Daily | Denmark |
| European Parliament Open Data | Active | EP-ODP-REUSE | Yes | No | Daily | EU / DK MEP votes |
| EEA | Active | CC-BY-4.0-EEA | Yes, CC BY 4.0 | No | Daily | EEA / EU countries in the published series |
| OECD Data Explorer | Active | OECD-TERMS-DATA | Yes, with citation | **Yes (`flow_down_required = true`)** | Daily | DK, DE, FR and selected comparators in the registered SDMX keys |
| ENTSO-E Transparency | Ready | CC-BY-4.0-ENTSOE | Only CC BY 4.0 articles | No | Hourly source; daily platform refresh once `ENTSOE_API_TOKEN` is set | DK bidding zones and DK interconnectors to DE-LU, NO2, SE3 and SE4; MD, TR, BritNed, IFA, Nemo Link excluded |
| TED Search API v3 | Active | EU-TED-REUSE | Yes | No | Daily | EU buyers, with a Danish slice |
| EU Transparency Register | Active | EU-TR-REUSE | Yes | No | Daily XML export | Registered organisations worldwide, including Danish registrants |
| EU financial sanctions | Active | EU-SANCTIONS-REUSE | Yes | No | Daily | Consolidated EU listings by programme. Official FSF files now require EU Login; the connector falls back to the official EU Sanctions Map API |

HowTheyVote.eu is not a source. ODbL share-alike is incompatible with the published Gold reuse rules.

## Gold marts

| Mart | Sources | Update cadence | Filters | Notes |
|---|---|---|---|---|
| `eu_macro_panel` | eurostat, ecb, dst, eea, oecd | Daily | `geo`, `date_from`, `date_to`, `limit`, `offset`, `format` | OECD rows set `_flow_down_required = true` |
| `eu_parliament_votes` | ep_opendata | Daily | `date_from`, `date_to`, `limit`, `offset`, `format` | Includes Danish vote splits and party discipline |
| `eu_energy_flows` | entsoe | Daily when token is present; fixture-backed until then | `geo`, `date_from`, `date_to`, `limit`, `offset`, `format` | Articles 6.1.b, 12.1.g, 17.1.g only |
| `ted_dk_eu_tenders` | ted | Daily | `geo`, `date_from`, `date_to`, `limit`, `offset`, `format` | Notice-level TED procurement for EU and Danish buyers |
| `ted_procurement_summary` | ted | Daily | `geo`, `date_from`, `date_to`, `limit`, `offset`, `format` | Counts and estimated values by country and CPV division |
| `eu_lobby_register_summary` | transparency_register | Daily | `geo`, `date_from`, `date_to`, `limit`, `offset`, `format` | Includes top EU spenders and Danish registered organisations. Spend ranks ignore declared amounts above €50 million as likely reporting outliers |
| `eu_sanctions_summary` | eu_sanctions | Daily | `date_from`, `date_to`, `limit`, `offset`, `format` | Counts by programme and entity type, plus 90-day additions |
| `eu_tobacco_measures` | ep_tobacco_measures | Daily | `geo`, `date_from`, `date_to`, `limit`, `offset`, `format` | EU-27 plus UK: minimum sales age, plain packaging, vape flavour bans, display bans and generational sales bans. Own compilation under `EP-COMPILED-EDITORIAL` |
| `eu_indonesia_agreements` | ep_indonesia_agreements | Daily | `date_from`, `date_to`, `limit`, `offset`, `format` | EU-Indonesia CEPA and IPA: signature, provisional application from 1 January 2027, European Parliament consent votes and 2025 bilateral trade figures. Own compilation under `EP-COMPILED-EDITORIAL` |
| `eu_indonesia_tariff_lines` | ep_indonesia_agreements | Daily | `date_from`, `date_to`, `limit`, `offset`, `format` | EU-Indonesia CEPA: share of tariff lines made duty-free on day one and in the final state, per direction of trade. Own compilation under `EP-COMPILED-EDITORIAL` |
| `news_signals` | eurostat, ted, transparency_register, eu_sanctions | Daily | `geo`, `date_from`, `date_to`, `limit`, `offset`, `format` | Danish headlines plus English summaries on `/v1/signals/latest` |
| `dim_country` | country seed | Daily | `geo`, `limit`, `offset`, `format` | ISO-2, ISO-3, Eurostat geo, NUTS-0 and ENTSO-E EIC area codes |
| `dim_organization` | transparency_register, ted, eu_sanctions | Daily | `geo`, `limit`, `offset`, `format` | Deterministic organisation matching across the Transparency Register, TED buyers and EU sanctions |
| `bridge_org_signals` | transparency_register, ted, eu_sanctions | Daily | `limit`, `offset`, `format` | Links resolved organisations to lobby spend, TED tenders and sanctions listings |

## Registered datasets

### Eurostat
`prc_hicp_minr`, `une_rt_m`, `nama_10_gdp`, `namq_10_gdp`, `nrg_pc_204`, `migr_asyappctza`, `demo_pjan`, `ext_st_sitc` (live successor `ext_lt_intertrd`).

### ECB
`FM.D.U2.EUR.4F.KR.DFR.LEV`, `MIR.M.U2.B.A2C.AM.R.A.2250.EUR.N`, `HICP.M.U2.N.000000.4D0.ANR`, `EXR.D.DKK.EUR.SP00.A`, `EXR.D.USD.EUR.SP00.A`.

### Danmarks Statistik
`PRIS9`, `AULAAR`, `NAN1`, `FOLK1A`.

### European Parliament
`meps`, `plenary_decisions`.

### EEA
`ghg_inventory_total`, `air_quality_pm10`, `res_share_total`.

### OECD
`DF_KEI_CPI_GY`, `DF_IALFS_UNE_M`, `DF_QNA_GDP_GY`. Every OECD row requires flow-down of OECD terms and the citation `OECD (year), dataset, source, DOI/URL, accessed date`.

### ENTSO-E
Commercial: `physical_flows` (12.1.g), `load_forecast_da` (6.1.b), `imbalance_prices` (17.1.g).  
Blocked from Gold: `day_ahead_prices` (Art. 12.1.d / A44), `ua_balancing_capacity` excluded UA items.

### TED
`notices` from `POST https://api.ted.europa.eu/v3/notices/search` (no API key). Recent EU notices plus Danish buyer notices.

### EU Transparency Register
`organisations` from the official XML open-data export at `https://ec.europa.eu/transparencyregister/public/files/ODP/download/XML/latest`.

### EU financial sanctions
`consolidated`. The official FSF CSV/XML URLs on `webgate.ec.europa.eu/fsd/fsf` now redirect to EU Login (HTTP 401/303) and are no longer anonymously downloadable. The live connector therefore uses the official EU Sanctions Map API (`https://www.sanctionsmap.eu/api/v1/regime`), which republishes FSF members. OpenSanctions `eu_fsf` remains a last-resort public fallback.

## License matrix

| Series / rule | In commercial Gold? | Redistribution |
|---|---|---|
| Eurostat EU-27 / EFTA / candidates / aggregates | Yes | Allowed with Eurostat attribution, DOI and access date |
| Eurostat US, CN, JP and other third-country geos | No | Blocked in Silver/Gold |
| Eurostat CH/LI trade (HS, SITC, BEC, NSTR) | No | Blocked |
| Eurostat AT 8-digit CN trade | No | Blocked |
| ECB reference series | Yes | Attribution must be exactly `Source: ECB statistics.` |
| DST StatBank tables | Yes | Attribution `StatBank.dk/<table>`; own calculations marked separately |
| EP Open Data votes and MEPs | Yes | Attribution to the Open Data Portal |
| EEA GHG, PM10, renewable share | Yes | CC BY 4.0, name EEA |
| OECD KEI / LFS / QNA | Yes | **`flow_down_required = true`**. Downstream users inherit OECD terms |
| ENTSO-E physical flows, load forecast, imbalance prices | Yes, when ingested | CC BY 4.0 |
| ENTSO-E day-ahead prices Art. 12.1.d | **No** | Never published commercially |
| ENTSO-E MD, TR, BritNed, IFA, Nemo Link, excluded UA items | **No** | Filtered in Silver |
| TED procurement notices | Yes | Attribution to TED / Publications Office |
| EU Transparency Register organisations | Yes | Attribution to the EU Transparency Register |
| EU sanctions listings and programme summaries | Yes | Attribution to the EU Sanctions Map / FSF |

## Access

- Catalog: `GET /v1/catalog`
- Ontology: `GET /v1/ontology`
- Data Package: `GET /v1/datapackage.json`
- Query: `GET /v1/marts/{mart_name}?geo=DK&date_from=2024-01&date_to=2026-12&limit=100&format=json`
- Open mart extract: `GET /v1/marts/{mart_name}?country=DK&limit=100&format=json` (max 1000 rows, no API key)
- Catalog Explorer preview: `GET /v1/marts/{mart_name}?preview=true` (max 20 rows)
- Signals: `GET /v1/signals/latest`
- Guides: `GET /llms.txt`, `GET /llms-full.txt`, `GET /for-ai`, `GET /for-ai.json`, `GET /for-ai.txt`
- Delta Sharing share `eu_data_gold`, schema `gold`, locations `s3://eu-data-lake/gold/...`
- Worker serving copies on R2: `exports/<mart>.json|csv|parquet` and `gold/<mart>.json|parquet`
- Public hosts: `https://api.europaposten.dk` and `https://api.theeuropost.eu`
- Deployment: `docs/commercial/CLOUDFLARE_WORKER.md`
