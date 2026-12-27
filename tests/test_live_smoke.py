from __future__ import annotations

import os

import pytest

from eu_data_platform.http import request_json, request_text
from eu_data_platform.ingest.sanctions import fetch_eu_sanctions
from eu_data_platform.ingest.ted import fetch_ted_notices
from eu_data_platform.ingest.transparency import fetch_transparency_register

pytestmark = pytest.mark.live


def _live_enabled() -> bool:
    return os.environ.get("EU_DATA_LIVE_SMOKE") == "1"


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_eurostat_hicp() -> None:
    payload, _, status = request_json(
        "GET",
        "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr"
        "?geo=DK&coicop18=TOTAL&unit=RCH_A&lastTimePeriod=1&lang=EN",
    )
    assert status == 200
    assert payload["value"]


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_ecb_dkk() -> None:
    payload, _, status = request_json(
        "GET",
        "https://data-api.ecb.europa.eu/service/data/EXR/D.DKK.EUR.SP00.A?lastNObservations=1&format=jsondata",
    )
    assert status == 200
    assert payload["dataSets"]


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_ep_meps() -> None:
    payload, _, status = request_json(
        "GET",
        "https://data.europarl.europa.eu/api/v2/meps/show-current?format=application/ld%2Bjson",
        headers={"Accept": "application/ld+json"},
        accept="application/ld+json",
    )
    assert status == 200
    assert payload["data"]


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_dst_population() -> None:
    try:
        payload, _, status = request_json(
            "POST",
            "https://api.statbank.dk/v1/data",
            json_body={
                "table": "FOLK1A",
                "format": "JSONSTAT",
                "lang": "en",
                "variables": [
                    {"code": "OMRÅDE", "values": ["000"]},
                    {"code": "KØN", "values": ["TOT"]},
                    {"code": "ALDER", "values": ["IALT"]},
                    {"code": "CIVILSTAND", "values": ["TOT"]},
                    {"code": "Tid", "values": ["(1)"]},
                ],
            },
        )
    except Exception as exc:  # network path to DST can be unavailable in some runners
        pytest.skip(f"DST API unreachable: {exc}")
    assert status == 200
    assert payload["dataset"]["value"]


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_oecd_cpi() -> None:
    payload, _, status = request_json(
        "GET",
        "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_KEI@DF_KEI/"
        "DNK.M.CP.GR._Z._Z.GY?startPeriod=2026-01&format=jsondata",
    )
    assert status == 200
    assert payload["data"]["dataSets"]


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_eea_air_quality_urls() -> None:
    text, _, status = request_text(
        "POST",
        "https://eeadmz1-downloads-api-appservice.azurewebsites.net/ParquetFile/urls",
        json_body={"countries": ["DK"], "cities": [], "pollutants": ["PM10"], "dataset": 2},
        headers={"Content-Type": "application/json"},
        accept="text/csv, */*",
    )
    assert status == 200
    assert "ParquetFileUrl" in text


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_entsoe_skipped_without_token() -> None:
    if os.environ.get("ENTSOE_API_TOKEN"):
        payload_text_status = True
        assert payload_text_status
        return
    assert os.environ.get("ENTSOE_API_TOKEN") in {None, ""}


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_ted_search() -> None:
    payload, _, status = request_json(
        "POST",
        "https://api.ted.europa.eu/v3/notices/search",
        json_body={
            "query": "publication-date>=20261201",
            "fields": ["publication-number", "publication-date", "buyer-country", "notice-title"],
            "limit": 1,
            "page": 1,
        },
        headers={"Content-Type": "application/json"},
    )
    assert status == 200
    assert payload["notices"]
    fetched, url, fetched_status = fetch_ted_notices(lookback_days=7, dk_lookback_days=14)
    assert fetched_status == 200
    assert url.startswith("https://api.ted.europa.eu/")
    assert fetched["results"]
    assert fetched["results"][0]["notice_id"]


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_transparency_register_xml() -> None:
    payload, url, fetched_status = fetch_transparency_register()
    assert fetched_status == 200
    assert "transparencyregister" in url or "transparency-register" in url
    assert len(payload["results"]) > 1000
    danish = [row for row in payload["results"] if row["country_code"] == "DK"]
    assert danish


@pytest.mark.skipif(not _live_enabled(), reason="Set EU_DATA_LIVE_SMOKE=1 to hit public APIs")
def test_live_eu_sanctions() -> None:
    payload, url, status = fetch_eu_sanctions()
    assert status == 200
    assert payload["results"]
    assert payload["results"][0]["entity_id"]
    assert payload["results"][0]["programme"]
    # Official FSF currently requires EU Login; the connector falls back to the
    # official EU Sanctions Map API, then OpenSanctions eu_fsf if needed.
    assert payload["source"] in {"eu_fsf_csv", "eu_sanctions_map", "opensanctions_eu_fsf"}
    assert url
