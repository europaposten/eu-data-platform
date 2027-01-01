from __future__ import annotations

import csv
from pathlib import Path

from eu_data_platform.export.catalog import (
    GOLD_DESCRIPTIONS,
    GOLD_SOURCES,
    GOLD_UPSTREAM,
)
from eu_data_platform.licenses.rules import commercial_eligible, load_registry
from eu_data_platform.warehouse import GOLD_TABLES

MART = "eu_tobacco_measures"
SEED = Path(__file__).resolve().parents[1] / "dbt_project" / "seeds" / "eu_tobacco_measures_raw.csv"


def _rows() -> list[dict[str, str]]:
    with SEED.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_mart_is_registered() -> None:
    assert MART in GOLD_TABLES
    assert MART in GOLD_UPSTREAM
    assert MART in GOLD_SOURCES
    assert MART in GOLD_DESCRIPTIONS


def test_tobacco_source_is_commercially_usable_own_compilation() -> None:
    registry = load_registry()
    source = registry["sources"]["ep_tobacco_measures"]
    assert source["license_id"] == "EP-COMPILED-EDITORIAL"
    assert source["commercial_reuse"] is True
    assert commercial_eligible("ep_tobacco_measures", "eu_tobacco_measures_2027", "DK") is True


def test_seed_covers_eu27_and_united_kingdom() -> None:
    rows = _rows()
    assert len(rows) == 28
    eu27 = [row for row in rows if row["region"] == "eu27"]
    uk = [row for row in rows if row["region"] == "uk"]
    assert len(eu27) == 27
    assert sorted(row["country_code"] for row in eu27) == sorted(
        [
            "AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR",
            "GR", "HR", "HU", "IE", "IT", "LT", "LU", "LV", "MT", "NL", "PL",
            "PT", "RO", "SE", "SI", "SK",
        ]
    )
    assert [row["country_code"] for row in uk] == ["GB"]
    assert uk[0]["generational_ban"] == "yes"
    assert uk[0]["generational_cutoff"] == "2009-01-01"
    assert uk[0]["in_force_from"] == "2027-01-01"


def test_measure_values_use_the_shared_vocabulary() -> None:
    allowed = {"yes", "no", "partly"}
    for row in _rows():
        assert row["generational_ban"] in allowed
        for column in ("plain_packaging", "vape_flavour_ban", "display_ban"):
            assert row[column] in allowed | {""}
