# EU Data Platform — open-data commons

License-attributed European statistics for newsrooms, researchers, civic technologists and public institutions. One Gold layer, three delivery modes: open REST API, Parquet/CSV extracts, and Delta Sharing into Databricks.

## English

**Project.** Daily Bronze/Silver/Gold pipeline over Eurostat, ECB, Danmarks Statistik, European Parliament Open Data, EEA, OECD, ENTSO-E, TED, the EU Transparency Register and EU sanctions. Users query `eu_macro_panel`, `eu_parliament_votes`, `eu_energy_flows`, `ted_dk_eu_tenders`, `ted_procurement_summary`, `eu_lobby_register_summary`, `eu_sanctions_summary`, `news_signals`, `dim_country`, `dim_organization` and `bridge_org_signals`.

**Why the Gold layer is reusable.** License guards run before publication. Eurostat third-country and blocked trade rows stay out. OECD rows carry `flow_down_required`. ENTSO-E day-ahead prices (Art. 12.1.d) never enter Gold. Every API response returns `X-Data-License` and `X-Flow-Down-Required`.

**Who it is for.**
- Media outlets: Danish/English news signals, charts, daily macro moves.
- Researchers and public affairs: Parliament votes, DK vs EU ranks, asylum, energy, climate.
- Civic technologists: filterable Gold marts with attribution already attached.
- Analysts: ECB rates, EUR/DKK, GDP, HICP, unemployment, with a path into Databricks.

**Access.** Catalog, marts and signals are open. No API key is required. See `/docs` on `https://api.europaposten.dk` or `https://api.theeuropost.eu`.

**Compliance line.** Published Gold follows upstream open-data licenses. Blocked ENTSO-E prices, OECD data without flow-down, and HowTheyVote ODbL extracts are not published.

**Start.** Open the Worker landing page, call `GET /v1/catalog`, or query `GET /v1/marts/eu_macro_panel?country=DK&limit=100`. Delta Sharing remains available for lakehouse readers through a `.share` profile.

## Dansk

**Projekt.** Daglig Bronze/Silver/Gold-pipeline over Eurostat, ECB, Danmarks Statistik, Europa-Parlamentets Open Data, EEA, OECD, TED, EU's lobbyregister og EU-sanktioner. ENTSO-E er klar, når `ENTSOE_API_TOKEN` er sat.

**Start.** `GET /v1/catalog` og `GET /v1/marts/eu_macro_panel` er åbne uden API-nøgle. Dokumentation: `/docs`.
