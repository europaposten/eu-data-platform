from __future__ import annotations

import json
from pathlib import Path

from eu_data_platform.licenses.rules import attribution_for, commercial_eligible, load_registry
from eu_data_platform.storage.backend import get_storage
from eu_data_platform.warehouse import gold_frame


def test_eea_oecd_sources_are_registered() -> None:
    registry = load_registry()
    assert "eea" in registry["sources"]
    assert "oecd" in registry["sources"]
    assert "entsoe" in registry["sources"]
    assert registry["sources"]["oecd"]["flow_down_required"] is True
    assert registry["sources"]["eea"]["license_id"] == "CC-BY-4.0-EEA"


def test_oecd_citation_and_flow_down() -> None:
    citation = attribution_for("oecd", "DF_KEI_CPI_GY", "2026-12-20")
    assert citation.startswith("OECD (2026),")
    assert "accessed 2026-12-20" in citation
    assert "Key short-term economic indicators" in citation


def test_entsoe_blocks_day_ahead_prices_and_excluded_geos() -> None:
    assert commercial_eligible("entsoe", "physical_flows", "DK-DE", article="12.1.g") is True
    assert commercial_eligible("entsoe", "load_forecast_da", "DK", article="6.1.b") is True
    assert commercial_eligible("entsoe", "imbalance_prices", "DK", article="17.1.g") is True
    assert (
        commercial_eligible(
            "entsoe",
            "day_ahead_prices",
            "DK",
            article="12.1.d",
            document_type="A44",
        )
        is False
    )
    assert commercial_eligible("entsoe", "physical_flows", "MD", article="12.1.g") is False
    assert commercial_eligible("entsoe", "load_forecast_da", "TR", article="6.1.b") is False
    assert (
        commercial_eligible(
            "entsoe",
            "physical_flows",
            "NL-GB",
            article="12.1.g",
            interconnector="BritNed",
            in_domain="GB",
            out_domain="NL",
        )
        is False
    )
    assert (
        commercial_eligible(
            "entsoe",
            "physical_flows",
            "FR-GB",
            article="12.1.g",
            interconnector="IFA",
        )
        is False
    )
    assert (
        commercial_eligible(
            "entsoe",
            "physical_flows",
            "BE-GB",
            article="12.1.g",
            interconnector="Nemo Link",
        )
        is False
    )
    assert (
        commercial_eligible(
            "entsoe",
            "ua_balancing_capacity",
            "UA",
            article="17.1.b",
            data_item=24,
        )
        is False
    )


def test_silver_flags_blocked_entsoe_rows(platform: Path) -> None:
    frame = get_storage().read_delta("silver/energy_observations").to_pandas()
    day_ahead = frame[frame["dataset_code"] == "day_ahead_prices"]
    assert not day_ahead.empty
    assert set(day_ahead["_is_commercial_eligible"].tolist()) == {False}
    blocked_geo = frame[frame["geo_code"].isin(["MD", "TR", "MD-RO", "TR-BG"])]
    assert not blocked_geo.empty
    assert set(blocked_geo["_is_commercial_eligible"].tolist()) == {False}
    connectors = frame[frame["interconnector"].isin(["BritNed", "IFA", "Nemo Link"])]
    assert not connectors.empty
    assert set(connectors["_is_commercial_eligible"].tolist()) == {False}
    ua = frame[frame["dataset_code"] == "ua_balancing_capacity"]
    assert not ua.empty
    assert set(ua["_is_commercial_eligible"].tolist()) == {False}


def test_gold_energy_excludes_day_ahead_and_blocked_connections(platform: Path) -> None:
    gold = gold_frame("eu_energy_flows")
    assert not gold.empty
    assert set(gold["article"]).isdisjoint({"12.1.d"})
    assert set(gold["document_type"]).isdisjoint({"A44"})
    assert set(gold["dataset_code"]).isdisjoint({"day_ahead_prices", "ua_balancing_capacity"})
    assert set(gold["geo_code"]).isdisjoint({"MD", "TR", "MD-RO", "TR-BG", "UA"})
    connectors = gold["interconnector"].fillna("")
    assert set(connectors).isdisjoint({"BritNed", "IFA", "Nemo Link"})
    assert bool(gold["_is_commercial_eligible"].all())
    macro = gold_frame("eu_macro_panel")
    eea = macro[macro["source_id"] == "eea"]
    oecd = macro[macro["source_id"] == "oecd"]
    assert not eea.empty
    assert not oecd.empty
    assert set(eea["_license_id"]) == {"CC-BY-4.0-EEA"}
    assert bool(oecd["_flow_down_required"].all())
    assert all(str(text).startswith("OECD (") for text in oecd["_source_attribution"])


def test_europaposten_chart_packs_and_markdown(platform: Path) -> None:
    from eu_data_platform.config import load_settings

    export_dir = load_settings().export_dir
    for chart_id in ("dk_hicp_vs_eu", "dk_unemployment_vs_eu"):
        path = export_dir / "europaposten" / "charts" / f"{chart_id}.json"
        chart = json.loads(path.read_text(encoding="utf-8"))
        assert chart["source_line"]
        assert chart["updated_at"]
        assert chart["meta"]["updated_at"]
        assert chart["meta"]["tenant_id"] == "europaposten"
        assert "DK" in chart["series"]
    markdown = (export_dir / "europaposten" / "news_signals.md").read_text(encoding="utf-8")
    assert "Nyhedstips til Europaposten" in markdown
    assert "Kilde:" in markdown
    assert "Tal:" in markdown
    assert "Afvigelse:" in markdown
