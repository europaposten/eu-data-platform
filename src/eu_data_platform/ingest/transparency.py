"""EU Transparency Register open-data XML connector."""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
from typing import Any

from eu_data_platform.http import HttpError, request_bytes

TR_XML_URL = "https://ec.europa.eu/transparencyregister/public/files/ODP/download/XML/latest"
TR_XML_ALIAS = "https://transparency-register.europa.eu/odplastorganisationxml_en"

INVALID_XML_REF = re.compile(r"&#x0*([0-9A-Fa-f]+);|&#0*([0-9]+);")

COUNTRY_NAME_TO_ISO2 = {
    "AUSTRIA": "AT",
    "BELGIUM": "BE",
    "BULGARIA": "BG",
    "CROATIA": "HR",
    "CYPRUS": "CY",
    "CZECH REPUBLIC": "CZ",
    "CZECHIA": "CZ",
    "DENMARK": "DK",
    "ESTONIA": "EE",
    "FINLAND": "FI",
    "FRANCE": "FR",
    "GERMANY": "DE",
    "GREECE": "GR",
    "HUNGARY": "HU",
    "IRELAND": "IE",
    "ITALY": "IT",
    "LATVIA": "LV",
    "LITHUANIA": "LT",
    "LUXEMBOURG": "LU",
    "MALTA": "MT",
    "NETHERLANDS": "NL",
    "POLAND": "PL",
    "PORTUGAL": "PT",
    "ROMANIA": "RO",
    "SLOVAKIA": "SK",
    "SLOVENIA": "SI",
    "SPAIN": "ES",
    "SWEDEN": "SE",
    "UNITED KINGDOM": "GB",
    "UNITED STATES": "US",
    "NORWAY": "NO",
    "SWITZERLAND": "CH",
    "ICELAND": "IS",
}


def _local(tag: str) -> str:
    return tag.split("}", 1)[-1]


def _child(node: ET.Element | None, name: str) -> ET.Element | None:
    if node is None:
        return None
    for child in list(node):
        if _local(child.tag) == name:
            return child
    return None


def _child_text(node: ET.Element | None, name: str) -> str:
    found = _child(node, name)
    if found is None or found.text is None:
        return ""
    return found.text.strip()


def _find_text(node: ET.Element, name: str) -> str:
    for child in node.iter():
        if _local(child.tag) == name and child.text:
            return child.text.strip()
    return ""


def _to_float(value: str | None) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(str(value).replace(" ", "").replace(",", "."))
    except ValueError:
        return None


def _range_midpoint(node: ET.Element | None) -> float | None:
    if node is None:
        return None
    absolute = _find_text(node, "absoluteCost")
    if absolute:
        return _to_float(absolute)
    minimum = _to_float(_find_text(node, "min"))
    maximum = _to_float(_find_text(node, "max"))
    if minimum is not None and maximum is not None:
        return (minimum + maximum) / 2.0
    return minimum if minimum is not None else maximum


def sanitize_tr_xml(xml_text: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        raw = match.group(1) or match.group(2) or ""
        base = 16 if match.group(1) is not None else 10
        try:
            codepoint = int(raw, base)
        except ValueError:
            return " "
        if codepoint in {0x9, 0xA, 0xD} or codepoint >= 0x20:
            return match.group(0)
        return " "

    return INVALID_XML_REF.sub(_replace, xml_text)


def _lobby_spend(org: ET.Element) -> tuple[float | None, str | None]:
    financial = _child(org, "financialData")
    closed = _child(financial, "closedYear") if financial is not None else None
    if closed is None:
        return None, None
    for field in ("totalBudget", "totalAnnualRevenue", "cost", "amount"):
        value = _range_midpoint(_child(closed, field))
        if value is not None:
            field_node = _child(closed, field)
            currency = (
                field_node.attrib.get("currency") if field_node is not None else None
            ) or "EUR"
            return value, "EUR" if currency in {"€", "EUR"} else currency
    client_total = 0.0
    found = False
    clients = _child(closed, "clients")
    if clients is not None:
        for client in clients:
            if _local(client.tag) != "client":
                continue
            revenue = _range_midpoint(_child(client, "revenue"))
            if revenue is not None:
                client_total += revenue
                found = True
    if found:
        return client_total, "EUR"
    return None, None


def parse_organisation(org: ET.Element) -> dict[str, Any] | None:
    org_id = _child_text(org, "identificationCode")
    name_node = _child(org, "name")
    name = _child_text(name_node, "originalName") or _find_text(org, "originalName")
    if not org_id or not name:
        return None
    head = _child(org, "headOffice")
    country_name = _child_text(head, "country").upper()
    country_code = COUNTRY_NAME_TO_ISO2.get(country_name, country_name[:2] if country_name else "")
    members = _child(org, "members")
    spend, currency = _lobby_spend(org)
    fte = _to_float(_child_text(members, "membersFTE"))
    accredited = _to_float(_child_text(org, "EPAccreditedNumber"))
    return {
        "organisation_id": org_id,
        "name": name,
        "acronym": _child_text(org, "acronym") or None,
        "country": country_name,
        "country_code": country_code,
        "city": _child_text(head, "city") or None,
        "category": _child_text(org, "registrationCategory"),
        "interest_represented": _child_text(org, "interestRepresented") or None,
        "lobby_spend_eur": spend,
        "currency": currency,
        "members_fte": fte,
        "ep_accredited_persons": int(accredited) if accredited is not None else None,
        "registration_date": (_child_text(org, "registrationDate") or "")[:10] or None,
        "last_update_date": (_child_text(org, "lastUpdateDate") or "")[:10] or None,
        "website": _child_text(org, "webSiteURL") or None,
    }


def parse_transparency_xml(xml_text: str) -> dict[str, Any]:
    cleaned = sanitize_tr_xml(xml_text)
    results: list[dict[str, Any]] = []
    export_date = None
    declared = None
    for _event, elem in ET.iterparse(io.StringIO(cleaned), events=("end",)):
        tag = _local(elem.tag)
        if tag == "exportDate" and elem.text:
            export_date = elem.text.strip()
        elif tag == "numberOfIR" and elem.text:
            declared = elem.text.strip()
        elif tag == "interestRepresentative":
            parsed = parse_organisation(elem)
            if parsed:
                results.append(parsed)
            elem.clear()
    if not results:
        raise HttpError("Transparency Register XML contained no organisations")
    return {
        "source": "eu_transparency_register_xml",
        "export_date": export_date,
        "declared_count": int(declared) if declared and declared.isdigit() else len(results),
        "results": results,
    }


def fetch_transparency_register() -> tuple[dict[str, Any], str, int]:
    last_error: Exception | None = None
    for url in (TR_XML_URL, TR_XML_ALIAS):
        try:
            raw, _, status = request_bytes("GET", url, timeout=240.0, retries=3)
            text = raw.decode("utf-8-sig", errors="replace")
            if "<interestRepresentative" not in text:
                raise HttpError(
                    f"Transparency Register download from {url} was not organisation XML"
                )
            payload = parse_transparency_xml(text)
            payload["source_url"] = url
            return payload, url, status
        except Exception as exc:  # try the official alias before failing the source
            last_error = exc
            continue
    raise HttpError(f"Transparency Register download failed: {last_error}")
