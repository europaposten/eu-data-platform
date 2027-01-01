"""Central-bank rates (#516) and household electricity prices (#525)."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from eu_data_platform.ingest.central_banks import expand_daily, load_segments
from eu_data_platform.licenses.rules import dataset_config, load_registry
from eu_data_platform.silver.transform import _central_bank_rows, _eurostat_rows

ROOT = Path(__file__).resolve().parents[1]


def _rates() -> list[dict]:
    payload = load_segments(ROOT / "contracts" / "central_bank_rates.json")
    return expand_daily(payload, end=date(2026, 12, 30))


def test_daily_series_covers_all_of_2026_for_ecb_and_six_countries() -> None:
    rows = _rates()
    countries = {row["country_code"] for row in rows}
    assert countries == {"EA", "DK", "SE", "CZ", "PL", "HU", "RO"}
    for country in countries:
        periods = [row["period"] for row in rows if row["country_code"] == country]
        assert len(periods) == 364  # 2026-01-01 .. 2026-12-30
        assert periods[0] == "2026-01-01"
        assert periods[-1] == "2026-12-30"


def test_year_end_values_and_swedish_change_date() -> None:
    rows = _rates()
    latest = {row["country_code"]: row for row in rows if row["period"] == "2026-12-30"}
    assert latest["EA"]["value_pct"] == 2.75
    assert latest["DK"]["value_pct"] == 2.35
    assert latest["SE"]["value_pct"] == 2.0
    # Verified update comment: Sweden rose 2026-11-11, not 2026-12-23.
    assert latest["SE"]["valid_from"] == "2026-11-11"
    assert latest["CZ"]["value_pct"] == 4.0
    assert latest["PL"]["value_pct"] == 3.75
    assert latest["HU"]["value_pct"] == 5.5
    assert latest["RO"]["value_pct"] == 6.5
    for row in latest.values():
        assert row["central_bank"]
        assert row["rate_type"]
        assert row["source_url"].startswith("https://")


def test_central_bank_silver_rows_carry_required_fields() -> None:
    payload = {"observations": _rates()[:5]}
    record = {
        "dataset_code": "national_policy_rates",
        "payload_json": json.dumps(payload),
        "ingested_at": "2026-12-31T00:00:00+00:00",
        "source_url": "contracts/central_bank_rates.json",
    }
    rows = _central_bank_rows(record)
    assert rows[0]["country_code"] == "EA"
    assert rows[0]["value_pct"] == rows[0]["obs_value"] == 2.0
    assert rows[0]["valid_from"] == "2026-01-01"
    assert rows[0]["retrieved_at"] == record["ingested_at"]
    assert rows[0]["source_url"].startswith("https://www.ecb.europa.eu")
    assert rows[0]["_is_commercial_eligible"] is True


def test_electricity_price_is_eurocent_per_kwh_with_siec_filter() -> None:
    dataset = dataset_config("eurostat", "nrg_pc_204")
    assert dataset["query"]["siec"] == "E7000"
    assert dataset["unit_code"] == "EUROCENT_PER_KWH"
    fixture = json.loads((ROOT / "tests" / "fixtures" / "eurostat" / "nrg_pc_204.json").read_text())
    record = {
        "dataset_code": "nrg_pc_204",
        "payload_json": json.dumps(fixture),
        "ingested_at": "2026-12-31T00:00:00+00:00",
        "source_url": "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nrg_pc_204?siec=E7000",
    }
    rows = _eurostat_rows(record)
    dk = [row for row in rows if row["geo_code"] == "DK" and row["period"] == "2025-S2"]
    assert dk and dk[0]["obs_value"] == 31.0  # fixture 0.31 EUR/kWh
    assert dk[0]["unit_code"] == "EUROCENT_PER_KWH"


def test_central_banks_registered_as_source() -> None:
    registry = load_registry(str(ROOT / "contracts" / "source_registry.yml"))
    assert "central_banks" in registry["sources"]


def test_series_window_comes_from_data_file_not_code() -> None:
    payload = load_segments(ROOT / "contracts" / "central_bank_rates.json")
    payload["series_start"] = "2026-12-29"
    payload["verified_at"] = "2026-12-30"
    # An end before verified_at still covers the verified backfill.
    rows = expand_daily(payload, end=date(2026, 12, 29))
    periods = sorted({row["period"] for row in rows})
    assert periods == ["2026-12-29", "2026-12-30"]


def test_central_bank_license_basis_documented_per_bank() -> None:
    registry = load_registry(str(ROOT / "contracts" / "source_registry.yml"))
    source = registry["sources"]["central_banks"]
    assert source["license_id"] == "ESCB-REUSE"
    assert set(source["license_notes"]) == {"EA", "DK", "SE", "CZ", "PL", "HU", "RO"}
