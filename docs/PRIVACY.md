# Privacy

`eu-data-platform` and its public web interface at [https://api.europaposten.dk](https://api.europaposten.dk) and [https://api.theeuropost.eu](https://api.theeuropost.eu) are built with privacy by design.

## Public API and Catalog Explorer (`api.europaposten.dk`, `api.theeuropost.eu`)

- **No authentication required:** All public endpoints (`/`, `/docs`, `/openapi.json`, `/llms.txt`, `/llms-full.txt`, `/for-ai`, `/for-ai.json`, `/for-ai.txt`, `/v1/*`) are open-access without registration or API keys.
- **No cookies:** The Worker sets no cookies.
- **No client-side analytics or tracking:** HTML pages (`/` and `/docs`) load zero third-party scripts, zero web fonts, and zero tracking pixels. All CSS and SVG icons are inlined.
- **Referrer privacy:** Every response includes `Referrer-Policy: no-referrer`.
- **No personal user data stored:** The Worker is stateless and reads only public catalog and Gold mart objects from object storage.

## Published datasets

The platform ingests official public statistics and public institutional registers (such as Eurostat, ECB, Danmarks Statistik, TED procurement notices, the EU Transparency Register, European Parliament voting records and EU Financial Sanctions lists). All published Gold datasets reflect official public records under their respective upstream open-data licenses.
