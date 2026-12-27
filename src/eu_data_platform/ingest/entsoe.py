"""Parse ENTSO-E Transparency Platform XML market documents."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from typing import Any

from eu_data_platform.geo.codes import geo_iso2

NS_STRIP = "}"
NO_MATCHING_DATA_CODE = "999"


def _local(tag: str) -> str:
    return tag.split(NS_STRIP, 1)[-1]


def _child_text(node: ET.Element, name: str) -> str | None:
    for child in node:
        if _local(child.tag) == name:
            return (child.text or "").strip() or None
    return None


def _find(node: ET.Element, name: str) -> ET.Element | None:
    for child in node.iter():
        if _local(child.tag) == name:
            return child
    return None


def _resolution_delta(resolution: str | None) -> timedelta:
    text = (resolution or "PT60M").upper()
    if text == "PT15M":
        return timedelta(minutes=15)
    if text == "PT30M":
        return timedelta(minutes=30)
    if text in {"PT60M", "PT1H"}:
        return timedelta(hours=1)
    if text == "P1D":
        return timedelta(days=1)
    return timedelta(hours=1)


def parse_entsoe_acknowledgement(xml_text: str) -> dict[str, str] | None:
    """Return acknowledgement code/text when the payload is an Acknowledgement document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None
    if _local(root.tag) != "Acknowledgement_MarketDocument":
        return None
    code_node = _find(root, "code")
    text_node = _find(root, "text")
    code = (code_node.text or "").strip() if code_node is not None else ""
    detail = (text_node.text or "").strip() if text_node is not None else xml_text
    return {"code": code, "text": detail}


def is_entsoe_no_matching_data(
    acknowledgement: dict[str, str] | None = None,
    detail: str = "",
) -> bool:
    """True when ENTSO-E reports that a single series has no matching data."""
    code = (acknowledgement or {}).get("code") or ""
    text = ((acknowledgement or {}).get("text") or detail or "").lower()
    return code == NO_MATCHING_DATA_CODE or "no matching data found" in text


def parse_entsoe_xml(xml_text: str) -> dict[str, Any]:
    acknowledgement = parse_entsoe_acknowledgement(xml_text)
    if acknowledgement is not None:
        detail = acknowledgement.get("text") or xml_text
        raise ValueError(f"ENTSO-E acknowledgement: {detail[:300]}")
    root = ET.fromstring(xml_text)
    document_type = _child_text(root, "type")
    series: list[dict[str, Any]] = []
    for node in root:
        if _local(node.tag) != "TimeSeries":
            continue
        in_domain = _child_text(node, "in_Domain.mRID")
        out_domain = (
            _child_text(node, "out_Domain.mRID")
            or _child_text(node, "outBiddingZone_Domain.mRID")
            or _child_text(node, "controlArea_Domain.mRID")
        )
        unit = (
            _child_text(node, "quantity_Measure_Unit.name")
            or _child_text(node, "price_Measure_Unit.name")
            or "MAW"
        )
        points: list[dict[str, Any]] = []
        for period in node:
            if _local(period.tag) != "Period":
                continue
            start_text = None
            resolution = _child_text(period, "resolution")
            interval = _find(period, "timeInterval")
            if interval is not None:
                start_text = _child_text(interval, "start")
            if not start_text:
                continue
            start = datetime.fromisoformat(start_text.replace("Z", "+00:00"))
            step = _resolution_delta(resolution)
            for point in period:
                if _local(point.tag) != "Point":
                    continue
                position = int(_child_text(point, "position") or "1")
                quantity = _child_text(point, "quantity") or _child_text(point, "price.amount")
                if quantity is None:
                    continue
                stamp = start + step * (position - 1)
                points.append(
                    {
                        "period": stamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "value": float(quantity),
                    }
                )
        geo_in = geo_iso2(in_domain or "")
        geo_out = geo_iso2(out_domain or "")
        geo_code = geo_in or geo_out
        if geo_in and geo_out and geo_in != geo_out:
            geo_code = f"{geo_out}-{geo_in}"
        series.append(
            {
                "in_domain": geo_in or in_domain,
                "out_domain": geo_out or out_domain,
                "in_eic": in_domain,
                "out_eic": out_domain,
                "geo_code": geo_code,
                "unit_code": unit,
                "points": points,
            }
        )
    return {"document_type": document_type, "series": series}


def interconnector_for(in_domain: str | None, out_domain: str | None) -> str | None:
    pair = {geo_iso2(in_domain or ""), geo_iso2(out_domain or "")}
    if pair == {"NL", "GB"}:
        return "BritNed"
    if pair == {"FR", "GB"}:
        return "IFA"
    if pair == {"BE", "GB"}:
        return "Nemo Link"
    return None
