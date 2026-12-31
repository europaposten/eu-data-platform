# Databricks and Delta Sharing quickstart

Lakehouse readers can load open Gold tables from Cloudflare R2 through Delta Sharing. The same Delta paths register 1:1 in Databricks Unity Catalog.

Generate a profile:

```bash
uv run eu-data sharing generate-profile --customer acme --endpoint https://sharing.example.dk/delta-sharing --out acme.share
```

## Five lines of Python

```python
import delta_sharing
profile = "acme.share"
table = "eu_data_gold.gold.eu_macro_panel"
df = delta_sharing.load_as_pandas(f"{profile}#{table}")
print(df.head())
```

Install the client once: `pip install delta-sharing pandas`.

## Databricks SQL / Spark

```python
df = spark.read.format("deltaSharing").load("acme.share#eu_data_gold.gold.eu_macro_panel")
df.createOrReplaceTempView("eu_macro_panel")
```

```sql
SELECT geo_code, period, indicator, obs_value, _source_attribution, _license_id, _flow_down_required
FROM eu_macro_panel
WHERE geo_code = 'DK'
ORDER BY period DESC
LIMIT 50;
```

Shared tables: `eu_macro_panel`, `eu_parliament_votes`, `eu_energy_flows`, `ted_dk_eu_tenders`, `ted_procurement_summary`, `eu_lobby_register_summary`, `eu_sanctions_summary`, `news_signals`, `dim_country`, `dim_organization`, `bridge_org_signals`. Locations on the sharing server: `s3://eu-data-lake/gold/<mart>`.

Keep OECD citation and flow-down terms when you redistribute `eu_macro_panel` rows with `_flow_down_required = true`. ENTSO-E day-ahead prices are not in the share.
