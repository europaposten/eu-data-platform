from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from eu_data_platform import pipeline
from eu_data_platform.api.query import _mart_source_health
from eu_data_platform.config import load_settings
from eu_data_platform.pipeline import SOURCE_TABLES, evaluate_sources
from eu_data_platform.warehouse import SILVER_TABLES

NOW = datetime(2027, 1, 1, 10, 31, tzinfo=UTC)


def _loaded_at(ages_days: dict[str, float | None]) -> dict[str, dict[str, datetime | None]]:
    loaded: dict[str, dict[str, datetime | None]] = {table: {} for table in SILVER_TABLES}
    for source_id, tables in SOURCE_TABLES.items():
        age = ages_days.get(source_id, 0)
        stamp = None if age is None else NOW - timedelta(days=age)
        for table in tables:
            if table == "macro_observations":
                loaded[table][source_id] = stamp
            else:
                loaded[table]["*"] = stamp
    return loaded


def _report(monkeypatch: pytest.MonkeyPatch, ages_days: dict[str, float | None]) -> dict:
    settings = load_settings()
    monkeypatch.setattr(
        pipeline, "_silver_loaded_at", lambda settings: _loaded_at(ages_days)
    )
    ingest_status = {
        "sources": [{"source_id": source_id, "status": "ok"} for source_id in SOURCE_TABLES]
    }
    return evaluate_sources(settings, ingest_status, {}, now=NOW)


def _by_source(report: dict) -> dict[str, dict]:
    return {item["source_id"]: item for item in report["sources"]}


def test_daily_source_eight_days_old_is_error(monkeypatch: pytest.MonkeyPatch) -> None:
    report = _report(monkeypatch, {"ecb": 8})
    ecb = _by_source(report)["ecb"]
    assert ecb["cadence"] == "daily"
    assert ecb["status"] == "stale"
    assert ecb["severity"] == "error"
    assert report["overall"] == "failed"
    assert "ecb" in report["stale_failures"]
    assert any("ecb" in problem and "stale" in problem for problem in report["problems"])


def test_monthly_source_nine_days_old_is_warning_and_green(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report = _report(monkeypatch, {"dst": 9})
    dst = _by_source(report)["dst"]
    assert dst["cadence"] == "monthly"
    assert dst["status"] == "stale"
    assert dst["severity"] == "warning"
    assert report["problems"] == []
    assert report["overall"] == "degraded"
    assert report["stale_warnings"] == ["dst"]
    assert report["stale_failures"] == []
    assert "dst" in report["degraded_sources"]
    assert any("dst" in warning for warning in report["warnings"])

    health = _mart_source_health("eu_macro_panel", report)
    assert health["status"] == "stale"
    assert health["severity"] == "warning"
    assert health["warning_sources"] == ["dst"]
    assert health["failed_sources"] == []


def test_monthly_source_far_over_threshold_is_error(monkeypatch: pytest.MonkeyPatch) -> None:
    report = _report(monkeypatch, {"dst": 120})
    dst = _by_source(report)["dst"]
    assert dst["cadence"] == "monthly"
    assert dst["status"] == "stale"
    assert dst["severity"] == "error"
    assert report["overall"] == "failed"
    assert report["stale_failures"] == ["dst"]
    assert any("dst" in problem and "stale" in problem for problem in report["problems"])

    health = _mart_source_health("eu_macro_panel", report)
    assert health["status"] == "stale"
    assert health["severity"] == "error"
    assert health["failed_sources"] == ["dst"]


def test_sources_without_data_are_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    report = _report(monkeypatch, {source_id: None for source_id in SOURCE_TABLES})
    assert all(item["status"] == "missing" for item in report["sources"])
    assert report["overall"] == "failed"
    assert "no source has data in Silver" in report["problems"]

    partial = _report(monkeypatch, {"dst": None})
    dst = _by_source(partial)["dst"]
    assert dst["status"] == "missing"
    assert partial["problems"] == []
    assert partial["overall"] == "degraded"
    assert "dst" in partial["degraded_sources"]
