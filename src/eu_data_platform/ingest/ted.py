"""TED Search API v3 connector for recent EU and Danish procurement notices."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

from eu_data_platform.geo.codes import geo_iso2
from eu_data_platform.http import HttpError, request_json

TED_SEARCH = "https://api.ted.europa.eu/v3/notices/search"
TED_FIELDS = [
    "publication-number",
    "publication-date",
    "buyer-country",
    "buyer-name",
    "classification-cpv",
    "notice-title",
    "estimated-value-lot",
    "estimated-value-cur-lot",
    "notice-type",
]
PAGE_SIZE = 100
MAX_PAGES = 3
LOOKBACK_DAYS = 14
DK_LOOKBACK_DAYS = 30


def _first_text(value: Any, preferred: tuple[str, ...] = ("eng", "dan", "deu", "fra")) -> str:
    if value in (None, ""):
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        for item in value:
            text = _first_text(item, preferred)
            if text:
                return text
        return ""
    if isinstance(value, dict):
        for lang in preferred:
            if lang in value:
                text = _first_text(value[lang], preferred)
                if text:
                    return text
        for item in value.values():
            text = _first_text(item, preferred)
            if text:
                return text
    return str(value).strip()


def _as_list(value: Any) -> list[Any]:
    if value in (None, ""):
        return []
    if isinstance(value, list):
        return value
    return [value]


def _sum_numbers(values: Any) -> float | None:
    total = 0.0
    found = False
    for item in _as_list(values):
        try:
            total += float(str(item).replace(" ", "").replace(",", "."))
            found = True
        except (TypeError, ValueError):
            continue
    return total if found else None


def _iso_date(value: Any) -> str:
    text = _first_text(value)
    if not text:
        return ""
    return text[:10]


def parse_ted_notice(notice: dict[str, Any]) -> dict[str, Any] | None:
    notice_id = _first_text(notice.get("publication-number") or notice.get("notice_id"))
    if not notice_id:
        return None
    countries = [_first_text(item).upper() for item in _as_list(notice.get("buyer-country"))]
    countries = [code for code in countries if code]
    buyer_country = countries[0] if countries else ""
    cpv_codes = []
    for item in _as_list(notice.get("classification-cpv")):
        code = _first_text(item)
        if code and code not in cpv_codes:
            cpv_codes.append(code)
    currencies = [
        _first_text(item).upper() for item in _as_list(notice.get("estimated-value-cur-lot"))
    ]
    currencies = [code for code in currencies if code]
    estimated_value = _sum_numbers(notice.get("estimated-value-lot"))
    title = _first_text(notice.get("notice-title") or notice.get("title"))
    buyer_name = _first_text(notice.get("buyer-name"))
    publication_date = _iso_date(notice.get("publication-date"))
    geo = geo_iso2(buyer_country) if buyer_country else ""
    return {
        "notice_id": notice_id,
        "publication_date": publication_date,
        "buyer_country": buyer_country,
        "geo_iso2": geo,
        "buyer_name": buyer_name,
        "cpv_code": cpv_codes[0] if cpv_codes else "",
        "cpv_division": (cpv_codes[0][:2] if cpv_codes else ""),
        "title": title,
        "estimated_value": estimated_value,
        "currency": currencies[0] if currencies else None,
        "notice_type": _first_text(notice.get("notice-type")),
        "is_danish": geo == "DK" or buyer_country in {"DK", "DNK"},
    }


def parse_ted_payload(payload: dict[str, Any]) -> list[dict[str, Any]]:
    notices = payload.get("results") or payload.get("notices") or []
    rows = []
    seen: set[str] = set()
    for item in notices:
        already_parsed = item.get("notice_id") and "publication-number" not in item
        parsed = item if already_parsed else parse_ted_notice(item)
        if not parsed:
            continue
        notice_id = str(parsed["notice_id"])
        if notice_id in seen:
            continue
        seen.add(notice_id)
        rows.append(parsed)
    return rows


def _search(query: str, *, page: int, limit: int = PAGE_SIZE) -> tuple[dict[str, Any], int]:
    body = {
        "query": query,
        "fields": TED_FIELDS,
        "limit": limit,
        "page": page,
        "scope": "ALL",
        "paginationMode": "PAGE_NUMBER",
    }
    payload, _, status = request_json(
        "POST",
        TED_SEARCH,
        json_body=body,
        headers={"Content-Type": "application/json"},
        timeout=60.0,
        retries=4,
    )
    if not isinstance(payload, dict):
        raise HttpError("TED Search API returned a non-object payload")
    return payload, status


def _collect(query: str, *, max_pages: int = MAX_PAGES) -> tuple[list[dict[str, Any]], int]:
    notices: list[dict[str, Any]] = []
    last_status = 200
    for page in range(1, max_pages + 1):
        payload, last_status = _search(query, page=page)
        batch = payload.get("notices") or []
        notices.extend(batch)
        total = int(payload.get("totalNoticeCount") or 0)
        if not batch or page * PAGE_SIZE >= total or len(batch) < PAGE_SIZE:
            break
    return notices, last_status


def fetch_ted_notices(
    *,
    lookback_days: int = LOOKBACK_DAYS,
    dk_lookback_days: int = DK_LOOKBACK_DAYS,
) -> tuple[dict[str, Any], str, int]:
    today = datetime.now(UTC).date()
    eu_from = (today - timedelta(days=lookback_days)).strftime("%Y%m%d")
    dk_from = (today - timedelta(days=dk_lookback_days)).strftime("%Y%m%d")
    eu_query = f"publication-date>={eu_from} SORT BY publication-date DESC"
    dk_query = f"buyer-country=DNK AND publication-date>={dk_from} SORT BY publication-date DESC"
    eu_notices, eu_status = _collect(eu_query)
    dk_notices, dk_status = _collect(dk_query, max_pages=2)
    parsed = parse_ted_payload({"notices": eu_notices + dk_notices})
    if not parsed:
        raise HttpError("TED Search API returned no notices")
    payload = {
        "source": "ted_search_api_v3",
        "queries": {"eu": eu_query, "dk": dk_query},
        "results": parsed,
        "raw_notice_count": len(eu_notices) + len(dk_notices),
    }
    return payload, TED_SEARCH, max(eu_status, dk_status)
