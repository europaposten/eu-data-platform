from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import httpx
import pytest

from eu_data_platform.config import load_settings
from eu_data_platform.http import request_json
from eu_data_platform.ingest.bronze import fetch_eurostat, ingest_all
from eu_data_platform.ingest.eea import parse_res_csv
from eu_data_platform.ingest.oecd import unfold_oecd_sdmx
from eu_data_platform.ingest.sanctions import parse_sanctions_payload
from eu_data_platform.ingest.ted import parse_ted_payload
from eu_data_platform.ingest.transparency import parse_transparency_xml
from eu_data_platform.silver.schemas import (
    LOBBY_SCHEMA,
    SANCTIONS_SCHEMA,
    TED_SCHEMA,
    validate_frame,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures"


def test_fixture_connectors_parse_without_network() -> None:
    ted = json.loads((FIXTURES / "ted" / "notices.json").read_text(encoding="utf-8"))
    ted_rows = parse_ted_payload(ted)
    assert ted_rows
    assert {row["notice_id"] for row in ted_rows}

    lobby = json.loads(
        (FIXTURES / "transparency" / "organisations.json").read_text(encoding="utf-8")
    )
    assert lobby["results"]
    xml_text = (FIXTURES / "transparency" / "sample.xml").read_text(encoding="utf-8")
    parsed_xml = parse_transparency_xml(xml_text)
    assert parsed_xml["results"]

    sanctions = json.loads((FIXTURES / "sanctions" / "entities.json").read_text(encoding="utf-8"))
    sanction_rows = parse_sanctions_payload(sanctions)
    assert sanction_rows

    oecd = json.loads((FIXTURES / "oecd" / "DF_KEI_CPI_GY.json").read_text(encoding="utf-8"))
    assert unfold_oecd_sdmx(oecd)

    res = parse_res_csv("country_code,year,res_share\nDK,2024,41.2\n")
    assert res["results"][0]["country_code"] == "DK"


def test_schema_contracts_accept_fixture_rows() -> None:
    import pandas as pd

    ted = parse_ted_payload(
        json.loads((FIXTURES / "ted" / "notices.json").read_text(encoding="utf-8"))
    )
    ted_frame = pd.DataFrame(ted)
    ted_frame["_source_attribution"] = "TED"
    ted_frame["_license_id"] = "EU-TED-REUSE"
    ted_frame["_is_commercial_eligible"] = True
    validate_frame(ted_frame, TED_SCHEMA)

    lobby = json.loads(
        (FIXTURES / "transparency" / "organisations.json").read_text(encoding="utf-8")
    )
    lobby_frame = pd.DataFrame(lobby["results"])
    lobby_frame["_source_attribution"] = "EU Transparency Register"
    lobby_frame["_license_id"] = "EU-TR-REUSE"
    lobby_frame["_is_commercial_eligible"] = True
    validate_frame(lobby_frame, LOBBY_SCHEMA)

    sanctions = parse_sanctions_payload(
        json.loads((FIXTURES / "sanctions" / "entities.json").read_text(encoding="utf-8"))
    )
    sanctions_frame = pd.DataFrame(sanctions)
    sanctions_frame["_source_attribution"] = "EU Sanctions"
    sanctions_frame["_license_id"] = "EU-SANCTIONS-REUSE"
    sanctions_frame["_is_commercial_eligible"] = True
    validate_frame(sanctions_frame, SANCTIONS_SCHEMA)


def test_fetch_eurostat_uses_fixture_mode() -> None:
    settings = replace(load_settings(), mode="fixture")
    payload, url, status, etag = fetch_eurostat(
        settings, {"dataset_code": "prc_hicp_minr"}
    )
    assert status == 200
    assert url.startswith("fixture://eurostat/")
    assert etag is None
    assert payload


def test_request_json_retries_timeouts(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {"count": 0}

    class BoomClient:
        def __init__(self, *args, **kwargs) -> None:
            self.timeout = kwargs.get("timeout")

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def request(self, method, url, json=None, headers=None):
            calls["count"] += 1
            if calls["count"] < 3:
                raise httpx.TimeoutException("slow upstream")
            response = httpx.Response(200, json={"ok": True})
            return response

    monkeypatch.setattr(httpx, "Client", BoomClient)
    monkeypatch.setattr("eu_data_platform.http._sleep", lambda attempt, **kwargs: None)
    payload, _, status = request_json("GET", "https://example.test/data", retries=4, timeout=12.0)
    assert status == 200
    assert payload == {"ok": True}
    assert calls["count"] == 3


def test_live_source_failure_is_isolated(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    lake = tmp_path / "lake"
    warehouse = tmp_path / "warehouse"
    warehouse.mkdir()
    monkeypatch.setenv("EU_DATA_MODE", "live")
    monkeypatch.setenv("EU_DATA_STORAGE", "local")
    monkeypatch.setenv("EU_DATA_LAKE_URI", str(lake))
    monkeypatch.setenv("EU_DATA_WAREHOUSE", str(warehouse / "eu_data.duckdb"))
    monkeypatch.setenv("ENTSOE_API_TOKEN", "fixture-token")
    settings = replace(load_settings(), mode="live", lake_uri=str(lake))

    def boom(*args, **kwargs):
        raise RuntimeError("upstream down")

    monkeypatch.setattr("eu_data_platform.ingest.bronze.fetch_ted", boom)
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_eurostat",
        lambda settings, dataset: (
            json.loads((FIXTURES / "eurostat" / f"{dataset['dataset_code']}.json").read_text()),
            "mock://eurostat",
            200,
            None,
        ),
    )
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_ecb",
        lambda settings, dataset: (
            json.loads((FIXTURES / "ecb" / f"{dataset['dataset_code']}.json").read_text()),
            "mock://ecb",
            200,
            None,
        ),
    )
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_dst",
        lambda settings, dataset: (
            json.loads((FIXTURES / "dst" / f"{dataset['dataset_code']}.json").read_text()),
            "mock://dst",
            200,
            None,
        ),
    )
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_ep",
        lambda settings: [
            (
                "meps",
                json.loads((FIXTURES / "ep" / "meps.json").read_text()),
                "mock://ep/meps",
                200,
                None,
            ),
            (
                "plenary_decisions",
                json.loads((FIXTURES / "ep" / "plenary_decisions.json").read_text()),
                "mock://ep/votes",
                200,
                None,
            ),
        ],
    )
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_eea",
        lambda settings, dataset: (
            json.loads((FIXTURES / "eea" / f"{dataset['dataset_code']}.json").read_text()),
            "mock://eea",
            200,
            None,
        ),
    )
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_oecd",
        lambda settings, dataset: (
            json.loads((FIXTURES / "oecd" / f"{dataset['dataset_code']}.json").read_text()),
            "mock://oecd",
            200,
            None,
        ),
    )
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_transparency",
        lambda settings: (
            json.loads((FIXTURES / "transparency" / "organisations.json").read_text()),
            "mock://tr",
            200,
            None,
        ),
    )
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_sanctions",
        lambda settings: (
            json.loads((FIXTURES / "sanctions" / "entities.json").read_text()),
            "mock://sanctions",
            200,
            None,
        ),
    )
    monkeypatch.setattr(
        "eu_data_platform.ingest.bronze.fetch_entsoe",
        lambda settings, dataset: (
            json.loads((FIXTURES / "entsoe" / f"{dataset['dataset_code']}.json").read_text()),
            "mock://entsoe",
            200,
            None,
        ),
    )
    records = ingest_all(settings)
    status = ingest_all.last_status  # type: ignore[attr-defined]
    failed = {item["source_id"] for item in status["sources"] if item["status"] == "failed"}
    assert "ted" in failed
    assert records
    assert any(record["source_id"] == "eurostat" for record in records)
