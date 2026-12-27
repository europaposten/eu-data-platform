"""EEA live fetch helpers for Discodata, air quality parquet and RES CSV."""

from __future__ import annotations

import csv
import io
import zipfile
from collections import defaultdict
from typing import Any
from urllib.parse import urlencode

from eu_data_platform.http import HttpError, request_bytes, request_json, request_text
from eu_data_platform.ingest.jsonstat import unfold_jsonstat

DISCODATA = "https://discodata.eea.europa.eu/sql"
AQ_URLS = "https://eeadmz1-downloads-api-appservice.azurewebsites.net/ParquetFile/urls"
EEA_RES_DATA = "https://sdi.eea.europa.eu/data/c3dd020b-986d-4252-961e-8bdcd0deb9ee"
EUROSTAT_BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data"
GHG_SQL = """
SELECT country_code, year, sector_code, pollutant_name, emissions
FROM [GHG_Inventory].[latest].[ghg_value]
WHERE pollutant_name = 'All greenhouse gases - (CO2 equivalent)'
  AND sector_code = 'TOTAL'
  AND year >= 2018
""".strip()
GHG_FALLBACK = (
    f"{EUROSTAT_BASE}/env_air_gge?format=JSON&lang=EN"
    "&airpol=GHG&unit=THS_T&src_crf=TOTXMEMO&sinceTimePeriod=2018"
)
RES_FALLBACK = (
    f"{EUROSTAT_BASE}/nrg_ind_ren?format=JSON&lang=EN"
    "&nrg_bal=REN&unit=PC&sinceTimePeriod=2018"
)


def fetch_ghg_discodata() -> tuple[dict[str, Any], str, int]:
    params = urlencode({"query": GHG_SQL, "p": "1", "nrOfHits": "5000"})
    url = f"{DISCODATA}?{params}"
    payload, _, status = request_json("GET", url, timeout=45.0, retries=4)
    if not isinstance(payload, dict) or "results" not in payload:
        raise HttpError("EEA Discodata GHG response missing results")
    if not payload["results"]:
        raise HttpError("EEA Discodata GHG response contained no rows")
    return payload, url, status


def fetch_ghg_inventory() -> tuple[dict[str, Any], str, int]:
    try:
        return fetch_ghg_discodata()
    except Exception as primary:
        payload, _, status = request_json("GET", GHG_FALLBACK)
        results = []
        for item in unfold_jsonstat(payload):
            geo = item.get("geo")
            period = item.get("time")
            if not geo or not period:
                continue
            results.append(
                {
                    "country_code": geo,
                    "year": str(period)[:4],
                    "sector_code": "TOTAL",
                    "pollutant_name": "All greenhouse gases - (CO2 equivalent)",
                    "emissions": float(item["obs_value"]),
                    "unit": "GG_CO2E",
                }
            )
        if not results:
            raise HttpError(
                f"EEA GHG fallback returned no rows after primary failure: {primary}"
            ) from primary
        return {"results": results, "source": "eurostat_env_air_gge"}, GHG_FALLBACK, status


def _csv_rows(csv_text: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff"))))


def fetch_air_quality_monthly(
    countries: list[str] | None = None,
) -> tuple[dict[str, Any], str, int]:
    import pyarrow.parquet as pq

    body = {
        "countries": countries or ["DK", "DE", "FR", "SE"],
        "cities": [],
        "pollutants": ["PM10"],
        "dataset": 2,
    }
    csv_text, _, status = request_text(
        "POST",
        AQ_URLS,
        json_body=body,
        headers={"Content-Type": "application/json"},
        accept="text/csv, application/json, */*",
    )
    urls = [
        row.get("ParquetFileUrl") or row.get("parquetFileUrl") or ""
        for row in _csv_rows(csv_text)
    ]
    urls = [url for url in urls if url]
    buckets: dict[tuple[str, str], list[float]] = defaultdict(list)
    for url in urls[:12]:
        raw, _, _ = request_bytes("GET", url)
        table = pq.read_table(io.BytesIO(raw))
        for item in table.to_pylist():
            validity = item.get("Validity")
            if validity not in (1, "1", None):
                continue
            start = item.get("Start")
            value = item.get("Value")
            point = str(item.get("Samplingpoint") or "")
            country = point.split("/", 1)[0] if "/" in point else point[:2]
            if start is None or value is None:
                continue
            period = str(start)[:7]
            buckets[(country, period)].append(float(value))
    results = [
        {
            "country_code": country,
            "period": period,
            "pollutant": "PM10",
            "obs_value": round(sum(values) / len(values), 3),
            "unit": "ug.m-3",
        }
        for (country, period), values in sorted(buckets.items())
        if values
    ]
    if not results:
        raise HttpError("EEA air quality download returned no observations")
    return {"results": results, "source": "eea_aq_download"}, AQ_URLS, status


def _decode_tabular_payload(raw: bytes) -> str:
    if raw[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            names = [
                name
                for name in archive.namelist()
                if name.lower().endswith((".csv", ".txt"))
            ]
            if not names:
                raise HttpError("EEA renewable energy ZIP contained no CSV")
            return archive.read(names[0]).decode("utf-8-sig")
    return raw.decode("utf-8-sig")


def fetch_res_share() -> tuple[dict[str, Any], str, int]:
    try:
        raw, _, status = request_bytes(
            "GET",
            EEA_RES_DATA,
            timeout=45.0,
            retries=4,
        )
        payload = parse_res_csv(_decode_tabular_payload(raw))
        if payload["results"]:
            return payload, EEA_RES_DATA, status
        raise HttpError("EEA renewable energy CSV contained no rows")
    except Exception as primary:
        payload, _, status = request_json("GET", RES_FALLBACK)
        results = []
        for item in unfold_jsonstat(payload):
            geo = item.get("geo")
            period = item.get("time")
            if not geo or not period:
                continue
            results.append(
                {
                    "country_code": geo,
                    "year": str(period)[:4],
                    "indicator": "res_share_total",
                    "obs_value": float(item["obs_value"]),
                    "unit": "PC",
                }
            )
        if not results:
            raise HttpError(
                f"EEA RES fallback returned no rows after primary failure: {primary}"
            ) from primary
        return {"results": results, "source": "eurostat_nrg_ind_ren"}, RES_FALLBACK, status


def parse_res_csv(csv_text: str) -> dict[str, Any]:
    reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")))
    results = []
    for row in reader:
        country = (
            row.get("country_code")
            or row.get("Country code")
            or row.get("country")
            or row.get("Country")
            or ""
        )
        year = row.get("year") or row.get("Year") or row.get("TIME_PERIOD")
        value = (
            row.get("res_share")
            or row.get("RES share")
            or row.get("Total RES share proxy")
            or row.get("obs_value")
            or row.get("value")
        )
        if not country or not year or value in (None, ""):
            continue
        results.append(
            {
                "country_code": country,
                "year": str(year)[:4],
                "indicator": "res_share_total",
                "obs_value": float(value),
                "unit": "PC",
            }
        )
    return {"results": results}
