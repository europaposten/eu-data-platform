# ENTSO-E Transparency Platform token

Live ENTSO-E ingest stays skipped until `ENTSOE_API_TOKEN` is set. The rest of the platform continues without it. Day-ahead prices (Art. 12.1.d / A44) remain blocked from Gold even after the token is added.

## Three-step runbook

1. **Create a free Transparency Platform account.** Open [https://transparency.entsoe.eu](https://transparency.entsoe.eu), register with a work email, confirm the message, and sign in. Registration and the Web API token are free.

2. **Request Restful API access and copy the security token.** In the signed-in account, open account settings and request Restful API access. If the portal asks for a manual approval, send the request to `transparency@entsoe.eu` from the same email and wait for confirmation. After approval, generate or reveal the security token in the account settings and copy it. Treat the token as a secret.

3. **Store the token as a GitHub Actions secret and rerun the daily pipeline.** In `europaposten/eu-data-platform` open **Settings → Secrets and variables → Actions → New repository secret**. Name: `ENTSOE_API_TOKEN`. Value: the token from step 2. Then run the `pipeline` workflow with `workflow_dispatch`, or wait for the 05:00 UTC schedule. Confirm `data/warehouse/ingest_status.json` shows `entsoe` as `ok` rather than `skipped`.

Local runs use the same variable:

```bash
export ENTSOE_API_TOKEN=...
uv run eu-data run --mode live
```

Do not commit the token. Do not put it in Delta Sharing profiles or API keys.
