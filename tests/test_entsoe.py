from __future__ import annotations

from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from eu_data_platform.config import load_settings
from eu_data_platform.geo.codes import geo_iso2
from eu_data_platform.http import HttpError
from eu_data_platform.ingest.bronze import fetch_entsoe, require_some_entsoe_series_success
from eu_data_platform.ingest.entsoe import parse_entsoe_xml
from eu_data_platform.licenses.rules import commercial_eligible, load_registry

DK1 = "10YDK-1--------W"
DK2 = "10YDK-2--------M"
DE_LU = "10Y1001A1001A82H"
DE_50HERTZ = "10YDE-VE-------2"
NO2 = "10YNO-2--------T"
SE3 = "10Y1001A1001A46L"
SE4 = "10Y1001A1001A47J"

NO_MATCHING_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Acknowledgement_MarketDocument>
  <Reason>
    <code>999</code>
    <text>No matching data found for Data item NET_CROSS_BORDER_PHYSICAL_FLOWS_R3 [12.1.G]
    (10YDK-1--------W, 10YDE-VE-------2) and interval
    2026-12-19T00:00:00Z/2026-12-21T00:00:00Z.</text>
  </Reason>
</Acknowledgement_MarketDocument>
"""

FLOW_XML = """<?xml version="1.0" encoding="UTF-8"?>
<GL_MarketDocument>
  <type>A11</type>
  <TimeSeries>
    <in_Domain.mRID>{in_domain}</in_Domain.mRID>
    <out_Domain.mRID>{out_domain}</out_Domain.mRID>
    <quantity_Measure_Unit.name>MAW</quantity_Measure_Unit.name>
    <Period>
      <timeInterval>
        <start>2026-12-19T00:00Z</start>
      </timeInterval>
      <resolution>PT60M</resolution>
      <Point>
        <position>1</position>
        <quantity>420</quantity>
      </Point>
    </Period>
  </TimeSeries>
</GL_MarketDocument>
"""

LOAD_XML = """<?xml version="1.0" encoding="UTF-8"?>
<GL_MarketDocument>
  <type>A65</type>
  <TimeSeries>
    <outBiddingZone_Domain.mRID>{zone}</outBiddingZone_Domain.mRID>
    <quantity_Measure_Unit.name>MAW</quantity_Measure_Unit.name>
    <Period>
      <timeInterval>
        <start>2026-12-19T00:00Z</start>
      </timeInterval>
      <resolution>PT60M</resolution>
      <Point>
        <position>1</position>
        <quantity>3100</quantity>
      </Point>
    </Period>
  </TimeSeries>
</GL_MarketDocument>
"""


def _entsoe_dataset(code: str) -> dict:
    for dataset in load_registry()["sources"]["entsoe"]["datasets"]:
        if dataset["dataset_code"] == code:
            return dataset
    raise AssertionError(f"missing ENTSO-E dataset {code}")


def _live_settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv("EU_DATA_ROOT", str(root))
    monkeypatch.setenv("EU_DATA_MODE", "live")
    monkeypatch.setenv("EU_DATA_STORAGE", "local")
    monkeypatch.setenv("EU_DATA_LAKE_URI", str(tmp_path / "lake"))
    monkeypatch.setenv("EU_DATA_WAREHOUSE", str(tmp_path / "warehouse.duckdb"))
    monkeypatch.setenv("ENTSOE_API_TOKEN", "test-token")
    return load_settings()


def test_entsoe_registry_uses_real_danish_border_pairs() -> None:
    physical = _entsoe_dataset("physical_flows")
    pairs = {(query["in_domain"], query["out_domain"]) for query in physical["queries"]}
    expected = {
        (DK1, DE_LU),
        (DE_LU, DK1),
        (DK2, DE_LU),
        (DE_LU, DK2),
        (DK1, NO2),
        (NO2, DK1),
        (DK1, SE3),
        (SE3, DK1),
        (DK2, SE4),
        (SE4, DK2),
    }
    assert pairs == expected
    assert all(DE_50HERTZ not in pair for pair in pairs)
    load = _entsoe_dataset("load_forecast_da")
    assert load["document_type"] == "A65"
    assert load["process_type"] == "A01"
    assert load["bidding_zones"] == [DK1, DK2]
    prices = _entsoe_dataset("day_ahead_prices")
    assert prices["document_type"] == "A44"
    assert prices["live_fetch"] is False
    assert prices["cc_by"] is False


def test_entsoe_eic_codes_map_to_commercial_geos() -> None:
    assert geo_iso2(DK1) == "DK"
    assert geo_iso2(DK2) == "DK"
    assert geo_iso2(DE_LU) == "DE"
    assert geo_iso2(NO2) == "NO"
    assert geo_iso2(SE3) == "SE"
    assert geo_iso2(SE4) == "SE"
    parsed = parse_entsoe_xml(FLOW_XML.format(in_domain=DE_LU, out_domain=DK1))
    assert parsed["series"][0]["geo_code"] == "DK-DE"
    parsed_no = parse_entsoe_xml(FLOW_XML.format(in_domain=NO2, out_domain=DK1))
    assert parsed_no["series"][0]["geo_code"] == "DK-NO"


def test_commercial_license_still_blocks_day_ahead_prices() -> None:
    assert commercial_eligible("entsoe", "physical_flows", "DK-DE", article="12.1.g") is True
    assert commercial_eligible("entsoe", "physical_flows", "DK-NO", article="12.1.g") is True
    assert commercial_eligible("entsoe", "physical_flows", "DK-SE", article="12.1.g") is True
    assert commercial_eligible("entsoe", "load_forecast_da", "DK", article="6.1.b") is True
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


def test_parse_entsoe_xml_still_raises_on_acknowledgement() -> None:
    with pytest.raises(ValueError, match="No matching data found"):
        parse_entsoe_xml(NO_MATCHING_XML)


def test_fetch_entsoe_skips_one_no_matching_series(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = _live_settings(monkeypatch, tmp_path)
    physical = _entsoe_dataset("physical_flows")
    calls: list[tuple[str, str]] = []

    def fake_request_text(method: str, url: str, **kwargs):
        query = parse_qs(urlparse(url).query)
        in_domain = query["in_Domain"][0]
        out_domain = query["out_Domain"][0]
        calls.append((in_domain, out_domain))
        if in_domain == DK1 and out_domain == DE_LU:
            return NO_MATCHING_XML, {}, 200
        return FLOW_XML.format(in_domain=in_domain, out_domain=out_domain), {}, 200

    monkeypatch.setattr("eu_data_platform.ingest.bronze.request_text", fake_request_text)
    with pytest.warns(UserWarning, match="ENTSO-E series skipped"):
        payload, _, status, _ = fetch_entsoe(settings, physical)
    assert status == 200
    assert payload["queries_attempted"] == len(physical["queries"])
    assert payload["queries_succeeded"] == len(physical["queries"]) - 1
    assert len(payload["series"]) == len(physical["queries"]) - 1
    assert (DK1, DE_LU) in calls
    assert all(DE_50HERTZ not in pair for pair in calls)
    geos = {series["geo_code"] for series in payload["series"]}
    assert "DK-DE" in geos
    assert "DK-NO" in geos
    assert "DK-SE" in geos


def test_fetch_entsoe_load_forecast_queries_dk1_and_dk2(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = _live_settings(monkeypatch, tmp_path)
    load = _entsoe_dataset("load_forecast_da")
    zones: list[str] = []

    def fake_request_text(method: str, url: str, **kwargs):
        query = parse_qs(urlparse(url).query)
        assert query["documentType"] == ["A65"]
        assert query["processType"] == ["A01"]
        zone = query["outBiddingZone_Domain"][0]
        zones.append(zone)
        return LOAD_XML.format(zone=zone), {}, 200

    monkeypatch.setattr("eu_data_platform.ingest.bronze.request_text", fake_request_text)
    payload, _, _, _ = fetch_entsoe(settings, load)
    assert zones == [DK1, DK2]
    assert payload["queries_succeeded"] == 2
    assert {series["geo_code"] for series in payload["series"]} == {"DK"}


def test_entsoe_raises_only_when_every_series_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = _live_settings(monkeypatch, tmp_path)
    physical = _entsoe_dataset("physical_flows")

    def fake_request_text(method: str, url: str, **kwargs):
        return NO_MATCHING_XML, {}, 200

    monkeypatch.setattr("eu_data_platform.ingest.bronze.request_text", fake_request_text)
    with pytest.warns(UserWarning, match="ENTSO-E series skipped"):
        payload, _, _, _ = fetch_entsoe(settings, physical)
    assert payload["series"] == []
    assert payload["queries_attempted"] == len(physical["queries"])
    assert payload["queries_succeeded"] == 0
    require_some_entsoe_series_success(settings, queries_attempted=10, queries_succeeded=1)
    with pytest.raises(ValueError, match="All configured ENTSO-E series failed"):
        require_some_entsoe_series_success(settings, queries_attempted=10, queries_succeeded=0)


def test_fetch_entsoe_skips_one_http_599_series(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = _live_settings(monkeypatch, tmp_path)
    physical = _entsoe_dataset("physical_flows")
    calls: list[tuple[str, str]] = []

    def fake_request_text(method: str, url: str, **kwargs):
        query = parse_qs(urlparse(url).query)
        in_domain = query["in_Domain"][0]
        out_domain = query["out_Domain"][0]
        calls.append((in_domain, out_domain))
        if in_domain == DK1 and out_domain == DE_LU:
            raise HttpError(
                "GET https://web-api.tp.entsoe.eu/api?documentType=A11 -> 599: "
                '{"uuAppErrorMap":{"uu-gateway-router/connectTimeout":'
                '{"message":"Unable to access service within time limit."}}}'
            )
        return FLOW_XML.format(in_domain=in_domain, out_domain=out_domain), {}, 200

    monkeypatch.setattr("eu_data_platform.ingest.bronze.request_text", fake_request_text)
    with pytest.warns(UserWarning, match="ENTSO-E series skipped"):
        payload, _, _, _ = fetch_entsoe(settings, physical)
    assert payload["queries_attempted"] == len(physical["queries"])
    assert payload["queries_succeeded"] == len(physical["queries"]) - 1
    assert len(payload["series"]) == len(physical["queries"]) - 1
    assert (DK1, DE_LU) in calls
    geos = {series["geo_code"] for series in payload["series"]}
    assert "DK-DE" in geos
    assert "DK-NO" in geos
    assert "DK-SE" in geos
    require_some_entsoe_series_success(
        settings,
        queries_attempted=payload["queries_attempted"],
        queries_succeeded=payload["queries_succeeded"],
    )


def test_fetch_entsoe_raises_when_every_series_http_599(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = _live_settings(monkeypatch, tmp_path)
    physical = _entsoe_dataset("physical_flows")

    def fake_request_text(method: str, url: str, **kwargs):
        raise HttpError(
            "GET https://web-api.tp.entsoe.eu/api?documentType=A11 -> 599: "
            '{"uuAppErrorMap":{"uu-gateway-router/connectTimeout":'
            '{"message":"Unable to access service within time limit."}}}'
        )

    monkeypatch.setattr("eu_data_platform.ingest.bronze.request_text", fake_request_text)
    with pytest.warns(UserWarning, match="ENTSO-E series skipped"):
        payload, _, _, _ = fetch_entsoe(settings, physical)
    assert payload["series"] == []
    assert payload["queries_attempted"] == len(physical["queries"])
    assert payload["queries_succeeded"] == 0
    with pytest.raises(ValueError, match="All configured ENTSO-E series failed"):
        require_some_entsoe_series_success(
            settings,
            queries_attempted=payload["queries_attempted"],
            queries_succeeded=payload["queries_succeeded"],
        )
