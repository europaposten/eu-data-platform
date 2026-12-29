from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import httpx
import pandas as pd
import pyarrow as pa
import pytest

import eu_data_platform.config as config_module
import eu_data_platform.ingest.bronze as bronze
from eu_data_platform.config import load_settings
from eu_data_platform.pipeline import CircuitBreakerError, check_freshness, run_pipeline
from eu_data_platform.silver.transform import build_silver
from eu_data_platform.storage.backend import get_storage
from eu_data_platform.warehouse import connect


def _outage(*args, **kwargs):
    raise RuntimeError("simulated upstream outage")


def _status(settings) -> dict:
    path = settings.repo_root / "data" / "warehouse" / "ingest_status.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _source_status(settings) -> dict:
    path = settings.repo_root / "data" / "warehouse" / "source_status.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _rows(settings, table: str) -> pd.DataFrame:
    return get_storage(settings).read_delta(f"silver/{table}").to_pandas()


def _gold_rows(settings, table: str) -> int:
    return len(get_storage(settings).read_delta(f"gold/{table}").to_pandas())


FIXTURE_FETCHERS = (
    "fetch_eurostat",
    "fetch_ecb",
    "fetch_dst",
    "fetch_ep",
    "fetch_eea",
    "fetch_oecd",
    "fetch_ted",
    "fetch_transparency",
    "fetch_sanctions",
    "fetch_entsoe",
)


def _no_network(*args, **kwargs):
    raise AssertionError("offline outage tests must not call upstream APIs")


@pytest.fixture
def live_like(platform: Path, monkeypatch: pytest.MonkeyPatch):
    """Fixture payloads, but source failures are tolerated as in live mode."""
    state = {"fetching_fixture": False}
    monkeypatch.setattr(
        config_module.Settings,
        "is_live",
        property(lambda self: not state["fetching_fixture"]),
    )
    monkeypatch.setenv("ENTSOE_API_TOKEN", "fixture-token")

    def from_fixture(fetcher):
        def fetch(settings, *args, **kwargs):
            previous = state["fetching_fixture"]
            state["fetching_fixture"] = True
            try:
                return fetcher(settings, *args, **kwargs)
            finally:
                state["fetching_fixture"] = previous

        return fetch

    for name in FIXTURE_FETCHERS:
        monkeypatch.setattr(bronze, name, from_fixture(getattr(bronze, name)))
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", _no_network)
    run_pipeline()
    yield


def test_parliament_outage_keeps_last_good_data_and_publishes(
    live_like, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = load_settings()
    before = len(_rows(settings, "parliament_meps"))
    gold_before = _gold_rows(settings, "eu_parliament_votes")
    assert before > 0

    monkeypatch.setattr(bronze, "fetch_ep", _outage)
    run_pipeline()

    ingest = {item["source_id"]: item for item in _status(settings)["sources"]}
    assert ingest["ep_opendata"]["status"] == "degraded"
    assert sorted(ingest["ep_opendata"]["carried_forward"]) == ["meps", "plenary_decisions"]
    assert len(_rows(settings, "parliament_meps")) == before
    assert len(_rows(settings, "parliament_votes")) > 0
    assert _gold_rows(settings, "eu_parliament_votes") == gold_before
    assert _gold_rows(settings, "eu_macro_panel") > 0

    health = _source_status(settings)
    states = {item["source_id"]: item["status"] for item in health["sources"]}
    assert states["ep_opendata"] == "degraded"
    assert states["eurostat"] == "ok"
    assert health["overall"] == "degraded"
    lake_health = get_storage(settings).read_json("status/source_status.json")
    assert lake_health["overall"] == "degraded"


def test_dst_outage_keeps_dst_rows_in_macro(live_like, monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_settings()
    before = _rows(settings, "macro_observations")
    dst_before = int((before["source_id"] == "dst").sum())
    assert dst_before > 0

    monkeypatch.setattr(bronze, "fetch_dst", _outage)
    run_pipeline()

    after = _rows(settings, "macro_observations")
    assert int((after["source_id"] == "dst").sum()) == dst_before
    ingest = {item["source_id"]: item for item in _status(settings)["sources"]}
    assert ingest["dst"]["status"] == "degraded"


def test_silver_keeps_previous_table_when_bronze_has_no_source(platform: Path) -> None:
    settings = load_settings()
    storage = get_storage(settings)
    before = len(_rows(settings, "parliament_meps"))
    records = [
        record
        for record in bronze.load_bronze_records(storage)
        if record["source_id"] != "ep_opendata"
    ]
    counts = build_silver(settings, bronze_records=records)
    assert counts["parliament_meps"] == before


def test_source_stale_beyond_threshold_fails_after_publish(
    platform: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = load_settings()
    run_pipeline()
    con = connect(settings)
    try:
        old = datetime.now(UTC).replace(tzinfo=None) - timedelta(days=9)
        for table in ("parliament_meps", "parliament_votes", "parliament_member_votes"):
            frame = con.execute(f"SELECT * FROM silver.{table}").fetch_df()
            frame["_ingested_at"] = old
            storage = get_storage(settings)
            storage.write_delta(
                f"silver/{table}", pa.Table.from_pandas(frame, preserve_index=False)
            )
    finally:
        con.close()
    from eu_data_platform.warehouse import load_silver

    load_silver(settings)
    with pytest.raises(CircuitBreakerError, match="stale"):
        check_freshness(settings, {"sources": []})
    health = _source_status(settings)
    states = {item["source_id"]: item["status"] for item in health["sources"]}
    assert states["ep_opendata"] == "stale"


def test_dst_fetch_uses_longer_timeout_and_more_retries(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict = {}

    def fake_request_json(method, url, **kwargs):
        seen.update(kwargs)
        return {"dataset": {}}, {}, 200

    monkeypatch.setattr(bronze, "request_json", fake_request_json)
    settings = load_settings()
    monkeypatch.setattr(config_module.Settings, "is_live", property(lambda self: True))
    bronze.fetch_dst(settings, {"dataset_code": "PRIS9", "query": {"table": "PRIS9"}})
    assert seen["timeout"] >= 90
    assert seen["retries"] >= 7
