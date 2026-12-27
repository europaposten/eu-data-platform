"""EU financial sanctions connector with official FSF first, Sanctions Map fallback."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime
from typing import Any

from eu_data_platform.http import HttpError, request_json, request_text

FSF_CSV_URL = (
    "https://webgate.ec.europa.eu/fsd/fsf/public/files/"
    "csvFullSanctionsList_1_1/content?token=dG9rZW4tMjAxNw"
)
SANCTIONS_MAP_REGIMES = "https://www.sanctionsmap.eu/api/v1/regime"
SANCTIONS_MAP_REGIME = "https://www.sanctionsmap.eu/api/v1/regime/{regime_id}"
OPENSANCTIONS_EU_FSF = "https://data.opensanctions.org/datasets/latest/eu_fsf/targets.simple.csv"


def _unix_to_date(value: Any) -> str | None:
    if value in (None, "", 0, "0"):
        return None
    try:
        stamp = int(value)
    except (TypeError, ValueError):
        text = str(value)
        return text[:10] if len(text) >= 10 else None
    if stamp > 10_000_000_000:
        stamp = stamp // 1000
    try:
        return datetime.fromtimestamp(stamp, UTC).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _entity_type(value: Any) -> str:
    text = str(value or "").strip().upper()
    if text in {"P", "PERSON", "INDIVIDUAL"}:
        return "person"
    if text in {"E", "ENTITY", "ENTERPRISE", "ORGANISATION", "ORGANIZATION"}:
        return "entity"
    if text in {"G", "GROUP"}:
        return "group"
    return text.lower() or "unknown"


def parse_sanctions_map_member(
    member: dict[str, Any], regime: dict[str, Any]
) -> dict[str, Any] | None:
    data = member.get("data") if isinstance(member.get("data"), dict) else member
    name = str(data.get("name") or "").strip()
    fsd_id = data.get("FSD_ID") or data.get("fsd_id") or data.get("id")
    if not name or fsd_id in (None, ""):
        return None
    programme = str(data.get("programme") or "").strip().upper()
    if not programme:
        programmes = regime.get("programme") or []
        programme = str(programmes[0]).upper() if programmes else f"REGIME-{regime.get('id')}"
    listed_on = _unix_to_date(data.get("creation_date") or data.get("listed_on"))
    return {
        "entity_id": str(fsd_id),
        "name": name.split(",")[0].strip(),
        "full_name": name,
        "entity_type": _entity_type(data.get("type")),
        "programme": programme,
        "regime_id": regime.get("id"),
        "regime_title": regime.get("specification") or programme,
        "listed_on": listed_on,
        "id_code": data.get("id_code"),
    }


def parse_sanctions_map_regime(payload: dict[str, Any]) -> list[dict[str, Any]]:
    regime = payload.get("data") if isinstance(payload.get("data"), dict) else payload
    rows: list[dict[str, Any]] = []
    for measure in ((regime.get("measures") or {}).get("data") or []):
        for listing in ((measure.get("lists") or {}).get("data") or []):
            for member in ((listing.get("members") or {}).get("data") or []):
                parsed = parse_sanctions_map_member(member, regime)
                if parsed:
                    rows.append(parsed)
    return rows


def parse_fsf_csv(csv_text: str) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")), delimiter=";")
    if reader.fieldnames and len(reader.fieldnames) == 1:
        reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")))
    rows = []
    for item in reader:
        entity_id = (
            item.get("Entity_LogicalId")
            or item.get("logicalId")
            or item.get("id")
            or item.get("Entity_EU_ReferenceNumber")
        )
        name = (
            item.get("NameAlias_WholeName")
            or item.get("Naal_WholeName")
            or item.get("name")
            or item.get("WholeName")
        )
        if not entity_id or not name:
            continue
        programme = (
            item.get("Entity_Regulation_Programme")
            or item.get("Programme")
            or item.get("programme")
            or ""
        )
        subject = item.get("Entity_SubjectType") or item.get("subjectType") or item.get("type")
        listed = (
            item.get("Entity_Regulation_PublicationDate")
            or item.get("publicationDate")
            or item.get("listed_on")
        )
        rows.append(
            {
                "entity_id": str(entity_id),
                "name": str(name).split(",")[0].strip(),
                "full_name": str(name),
                "entity_type": _entity_type(subject),
                "programme": str(programme).strip().upper() or "UNKNOWN",
                "regime_id": None,
                "regime_title": str(programme).strip() or "UNKNOWN",
                "listed_on": str(listed)[:10] if listed else None,
                "id_code": item.get("Entity_EU_ReferenceNumber"),
            }
        )
    return _dedupe(rows)


def parse_opensanctions_csv(csv_text: str) -> list[dict[str, Any]]:
    reader = csv.DictReader(io.StringIO(csv_text.lstrip("\ufeff")))
    rows = []
    for item in reader:
        entity_id = item.get("id")
        name = item.get("name")
        if not entity_id or not name:
            continue
        programs = [
            part.strip()
            for part in str(item.get("program_ids") or "").split(";")
            if part.strip()
        ]
        programme = programs[0].replace("EU-", "") if programs else "UNKNOWN"
        rows.append(
            {
                "entity_id": str(entity_id),
                "name": str(name),
                "full_name": str(name),
                "entity_type": _entity_type(item.get("schema")),
                "programme": programme,
                "regime_id": None,
                "regime_title": item.get("sanctions") or programme,
                "listed_on": str(item.get("first_seen") or "")[:10] or None,
                "id_code": item.get("identifiers"),
            }
        )
    return _dedupe(rows)


def parse_sanctions_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    results = payload.get("results") or []
    if results and results[0].get("entity_id"):
        return _dedupe(results)
    return _dedupe(results)


def _dedupe(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique = []
    for row in rows:
        key = str(row.get("entity_id"))
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(row)
    return unique


def _looks_like_csv(text: str) -> bool:
    head = text.lstrip()[:200].lower()
    if not text or head.startswith("<!doctype") or head.startswith("<html") or "ecas" in head:
        return False
    return "name" in head or "programme" in head or ";" in text.splitlines()[0]


def fetch_official_fsf() -> tuple[dict[str, Any], str, int]:
    text, _, status = request_text(
        "GET",
        FSF_CSV_URL,
        timeout=30.0,
        retries=2,
        accept="text/csv, application/xml, */*",
    )
    if status != 200 or not _looks_like_csv(text):
        raise HttpError(
            "Official EU FSF download requires EU Login / ECAS authentication "
            f"(HTTP {status}) and is no longer anonymously available"
        )
    rows = parse_fsf_csv(text)
    if not rows:
        raise HttpError("Official EU FSF CSV contained no rows")
    return {
        "source": "eu_fsf_csv",
        "fallback": False,
        "results": rows,
    }, FSF_CSV_URL, status


def fetch_sanctions_map() -> tuple[dict[str, Any], str, int]:
    listing, _, status = request_json("GET", SANCTIONS_MAP_REGIMES, timeout=60.0, retries=3)
    regimes = (listing or {}).get("data") or []
    if not regimes:
        raise HttpError("EU Sanctions Map regime list was empty")
    rows: list[dict[str, Any]] = []
    fetched = 0
    errors: list[str] = []
    for regime in regimes:
        if not regime.get("has_fsd_members") and not regime.get("has_lists"):
            continue
        regime_id = regime.get("id")
        url = SANCTIONS_MAP_REGIME.format(regime_id=regime_id)
        try:
            detail, _, _ = request_json("GET", url, timeout=60.0, retries=3)
            rows.extend(parse_sanctions_map_regime(detail if isinstance(detail, dict) else {}))
            fetched += 1
        except Exception as exc:
            errors.append(f"{regime_id}: {exc}")
            continue
    unique = _dedupe(rows)
    if not unique:
        raise HttpError(
            "EU Sanctions Map returned no listed persons or entities"
            + (f" ({'; '.join(errors[:3])})" if errors else "")
        )
    return {
        "source": "eu_sanctions_map",
        "fallback": True,
        "fallback_reason": (
            "Official FSF CSV/XML on webgate.ec.europa.eu now redirects to EU Login "
            "(ECAS) and returns HTTP 401/303 without authentication."
        ),
        "regimes_fetched": fetched,
        "regime_errors": errors[:10],
        "results": unique,
    }, SANCTIONS_MAP_REGIMES, status


def fetch_opensanctions_eu_fsf() -> tuple[dict[str, Any], str, int]:
    text, _, status = request_text("GET", OPENSANCTIONS_EU_FSF, timeout=60.0, retries=3)
    rows = parse_opensanctions_csv(text)
    if not rows:
        raise HttpError("OpenSanctions eu_fsf CSV contained no rows")
    return {
        "source": "opensanctions_eu_fsf",
        "fallback": True,
        "fallback_reason": (
            "Official FSF requires EU Login and the EU Sanctions Map fallback was unavailable. "
            "OpenSanctions eu_fsf is a public derivative of the EU FSF list."
        ),
        "results": rows,
    }, OPENSANCTIONS_EU_FSF, status


def fetch_eu_sanctions() -> tuple[dict[str, Any], str, int]:
    errors: list[str] = []
    try:
        return fetch_official_fsf()
    except Exception as exc:
        errors.append(f"fsf: {exc}")
    try:
        payload, url, status = fetch_sanctions_map()
        payload["upstream_errors"] = errors
        return payload, url, status
    except Exception as exc:
        errors.append(f"sanctions_map: {exc}")
    payload, url, status = fetch_opensanctions_eu_fsf()
    payload["upstream_errors"] = errors
    return payload, url, status
