from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient

from eu_data_platform.api.auth import bootstrap, reset_rate_limits, usage_count
from eu_data_platform.api.main import app
from eu_data_platform.config import load_settings
from eu_data_platform.storage.backend import get_storage
from eu_data_platform.warehouse import gold_frame


def test_silver_keeps_blocked_rows_flagged(platform: Path) -> None:
    storage = get_storage()
    frame = storage.read_delta("silver/macro_observations").to_pandas()
    blocked = frame[
        (frame["source_id"] == "eurostat") & (frame["geo_code"].isin(["US", "CN", "JP"]))
    ]
    assert not blocked.empty
    assert set(blocked["_is_commercial_eligible"].tolist()) == {False}
    trade = frame[frame["dataset_code"] == "ext_st_sitc"]
    ch = trade[trade["geo_code"] == "CH"]
    assert set(ch["_is_commercial_eligible"].tolist()) == {False}
    at8 = trade[(trade["geo_code"] == "AT") & (trade["cn_digits"] == 8)]
    assert set(at8["_is_commercial_eligible"].tolist()) == {False}


def test_gold_commercial_export_excludes_blocked_geo(platform: Path) -> None:
    panel = gold_frame("eu_macro_panel")
    eurostat = panel[panel["source_id"] == "eurostat"]
    assert set(eurostat["geo_code"]).isdisjoint({"US", "CN", "JP", "GB"})
    assert set(panel["geo_code"]).isdisjoint({"US", "CN", "JP"})
    assert bool(panel["_is_commercial_eligible"].all())
    ecb = panel[panel["source_id"] == "ecb"]
    assert set(ecb["_source_attribution"]) == {"Source: ECB statistics."}
    dkk = ecb[ecb["dataset_code"] == "EXR.D.DKK.EUR.SP00.A"].sort_values("period")
    assert list(dkk["obs_value"]) == [7.4751, 7.4756]
    assert dkk["obs_value_derived"].iloc[-1] == 7.4756 - 7.4751


def test_news_signals_and_static_export(platform: Path) -> None:
    signals = gold_frame("news_signals")
    types = set(signals["signal_type"])
    assert {"rank_extreme", "stddev_break", "quarterly_shift", "data_revision"} <= types
    assert {
        "ted_dk_tender",
        "ted_high_value",
        "ted_sector_spike",
        "lobby_top_spender",
        "lobby_dk_org",
        "sanctions_regime",
        "sanctions_recent",
    } <= types
    export_dir = load_settings().export_dir
    chart = json.loads((export_dir / "charts" / "dk_hicp_vs_eu.json").read_text(encoding="utf-8"))
    assert chart["source_line"]
    assert "DOI:" in chart["source_line"]
    customer = json.loads(
        (export_dir / "europaposten" / "charts" / "dk_hicp_vs_eu.json").read_text(encoding="utf-8")
    )
    assert customer["updated_at"]
    assert (export_dir / "europaposten" / "news_signals.md").exists()
    payload = json.loads((export_dir / "eu_macro_panel.json").read_text(encoding="utf-8"))
    assert payload["source_line"]
    assert (export_dir / "eu_macro_panel.parquet").exists()


def test_api_auth_charts_signals_and_usage(platform: Path) -> None:
    reset_rate_limits()
    bootstrap()
    client = TestClient(app)
    health = client.get("/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    open_mart = client.get("/v1/marts/eu_macro_panel", params={"limit": 5})
    assert open_mart.status_code == 200
    open_signals = client.get("/v1/signals/latest")
    assert open_signals.status_code == 200

    denied = client.get("/v1/datasets")
    assert denied.status_code == 401

    headers = {"X-API-Key": "test-key"}
    datasets = client.get("/v1/datasets", headers=headers)
    assert datasets.status_code == 200
    names = {item["dataset"] for item in datasets.json()["datasets"]}
    assert names == {
        "eu_macro_panel",
        "eu_parliament_votes",
        "eu_energy_flows",
        "ted_dk_eu_tenders",
        "ted_procurement_summary",
        "eu_lobby_register_summary",
        "eu_sanctions_summary",
        "eu_tobacco_measures",
        "eu_indonesia_agreements",
        "eu_indonesia_tariff_lines",
        "news_signals",
        "dim_country",
        "dim_organization",
        "bridge_org_signals",
    }
    assert datasets.json()["datasets"][0]["meta"]["attribution"]

    chart = client.get("/v1/charts/dk_hicp_vs_eu", headers=headers)
    assert chart.status_code == 200
    assert chart.json()["source_line"]
    assert "DK" in chart.json()["series"]

    signals = client.get("/v1/signals", headers=headers)
    assert signals.status_code == 200
    assert signals.json()["signals"]
    assert usage_count() >= 3


def test_api_rate_limit(platform: Path, monkeypatch) -> None:
    reset_rate_limits()
    monkeypatch.setenv("RATE_LIMIT_PER_MINUTE", "2")
    bootstrap()
    client = TestClient(app)
    headers = {"X-API-Key": "test-key"}
    assert client.get("/v1/signals", headers=headers).status_code == 200
    assert client.get("/v1/signals", headers=headers).status_code == 200
    limited = client.get("/v1/signals", headers=headers)
    assert limited.status_code == 429
