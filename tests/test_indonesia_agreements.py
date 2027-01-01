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

MARTS = ("eu_indonesia_agreements", "eu_indonesia_tariff_lines")
SEEDS = Path(__file__).resolve().parents[1] / "dbt_project" / "seeds"


def _rows(name: str) -> list[dict[str, str]]:
    with (SEEDS / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_marts_are_registered() -> None:
    for mart in MARTS:
        assert mart in GOLD_TABLES
        assert mart in GOLD_UPSTREAM
        assert mart in GOLD_SOURCES
        assert mart in GOLD_DESCRIPTIONS
        assert GOLD_SOURCES[mart] == ["ep_indonesia_agreements"]


def test_indonesia_source_is_commercially_usable_own_compilation() -> None:
    registry = load_registry()
    source = registry["sources"]["ep_indonesia_agreements"]
    assert source["license_id"] == "EP-COMPILED-EDITORIAL"
    assert source["commercial_reuse"] is True
    assert (
        commercial_eligible("ep_indonesia_agreements", "eu_indonesia_agreements_2027", None) is True
    )
    assert (
        commercial_eligible("ep_indonesia_agreements", "eu_indonesia_tariff_lines_2027", None)
        is True
    )


def test_agreements_cover_cepa_and_ipa_with_provisional_application_only() -> None:
    rows = _rows("eu_indonesia_agreements_raw.csv")
    assert [row["agreement_code"] for row in rows] == ["CEPA", "IPA"]
    for row in rows:
        assert row["signed_on"] == "2026-11-21"
        assert row["provisional_application_from"] == "2027-01-01"
        assert row["entry_into_force"] == ""
        assert row["status"] == "provisional_application"
        assert row["indonesia_leaves_gsp_on"] == "2027-01-01"
    cepa = rows[0]
    assert (
        cepa["ep_votes_for"],
        cepa["ep_votes_against"],
        cepa["ep_votes_abstentions"],
    ) == ("471", "91", "80")
    ipa = rows[1]
    assert (
        ipa["ep_votes_for"],
        ipa["ep_votes_against"],
        ipa["ep_votes_abstentions"],
    ) == ("528", "75", "40")


def test_tariff_lines_match_the_commission_figures() -> None:
    rows = _rows("eu_indonesia_tariff_lines_raw.csv")
    by_direction = {row["direction_code"]: row for row in rows}
    assert set(by_direction) == {"indonesia_on_eu_goods", "eu_on_indonesian_goods"}
    indonesia = by_direction["indonesia_on_eu_goods"]
    assert indonesia["duty_free_day_one_pct_lines"] == "78.7"
    assert indonesia["duty_free_final_pct_lines"] == "98.5"
    assert indonesia["eu_exporter_duty_saving_eur_million_per_year"] == "600"
    eu = by_direction["eu_on_indonesian_goods"]
    assert eu["duty_free_day_one_pct_lines"] == "90.4"
    assert eu["duty_free_final_pct_lines"] == "98.4"
    assert eu["eu_exporter_duty_saving_eur_million_per_year"] == ""
