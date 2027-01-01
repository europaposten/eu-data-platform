"""Hard commercial-license rules applied in Silver."""

from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from eu_data_platform.config import load_settings
from eu_data_platform.geo.codes import geo_iso2, is_commercial_geo

ENTSOE_CC_BY_ARTICLES = {"6.1.b", "6.1.c", "6.1.d", "6.1.e", "12.1.g", "17.1.g", "17.1.f"}
ENTSOE_BLOCKED_ARTICLES = {"12.1.d"}
ENTSOE_BLOCKED_DOCUMENT_TYPES = {"A44"}
ENTSOE_EXCLUDED_COUNTRIES = {"MD", "TR"}
ENTSOE_UA_EXCLUDED_ITEMS = {24, 26, 29, 30, 32, 33, 34, 35}
ENTSOE_EXCLUDED_INTERCONNECTORS = {"BRITNED", "IFA", "NEMO LINK", "NEMOLINK"}


@lru_cache(maxsize=1)
def load_registry(path: str | None = None) -> dict[str, Any]:
    registry_path = Path(path) if path else load_settings().registry_path
    with registry_path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle)


def source_config(source_id: str) -> dict[str, Any]:
    sources = load_registry()["sources"]
    if source_id not in sources:
        raise KeyError(f"Unknown source_id={source_id}")
    return sources[source_id]


def dataset_config(source_id: str, dataset_code: str) -> dict[str, Any]:
    for dataset in source_config(source_id).get("datasets", []):
        if dataset["dataset_code"] == dataset_code:
            return dataset
    return {"dataset_code": dataset_code}


def attribution_for(
    source_id: str,
    dataset_code: str,
    access_date: date | str,
    *,
    derived: bool = False,
) -> str:
    source = source_config(source_id)
    dataset = dataset_config(source_id, dataset_code)
    template = source["attribution_template"]
    if derived and source.get("derived_attribution_template"):
        template = source["derived_attribution_template"]
    doi = dataset.get("doi") or source.get("doi") or f"10.2908/{dataset_code}"
    year = str(access_date)[:4]
    source_name = dataset.get("source_name") or source.get("source_name") or source_id
    dataset_name = dataset.get("dataset_name") or dataset_code
    url = dataset.get("url") or source.get("homepage") or ""
    doi_or_url = dataset.get("doi") or url
    return template.format(
        dataset_code=dataset_code,
        dataset_name=dataset_name,
        doi=doi,
        doi_or_url=doi_or_url,
        url=url,
        source=source_name,
        year=year,
        access_date=str(access_date),
    )


def flow_down_required(source_id: str) -> bool:
    return bool(source_config(source_id).get("flow_down_required", False))


def _entsoe_geo_blocked(geo_code: str | None) -> bool:
    iso = geo_iso2(geo_code or "")
    return iso in ENTSOE_EXCLUDED_COUNTRIES or (geo_code or "").upper() in ENTSOE_EXCLUDED_COUNTRIES


def commercial_eligible(
    source_id: str,
    dataset_code: str,
    geo_code: str,
    *,
    classification: str | None = None,
    cn_digits: int | None = None,
    article: str | None = None,
    document_type: str | None = None,
    interconnector: str | None = None,
    in_domain: str | None = None,
    out_domain: str | None = None,
    data_item: int | None = None,
) -> bool:
    """Return whether a row may enter commercial Gold exports."""
    source = source_config(source_id)
    if not source.get("commercial_reuse", False):
        return False

    dataset = dataset_config(source_id, dataset_code)
    if dataset.get("commercial_override"):
        return True

    if source_id == "eurostat":
        if not is_commercial_geo(geo_code):
            return False
        if dataset.get("trade_dataset"):
            geo = geo_code.strip().upper()
            excluded = source.get("excluded_trade", {})
            trade_class = (classification or dataset.get("classification") or "").upper()
            if geo in set(excluded.get("declarant_countries", [])) and (
                not trade_class or trade_class in set(excluded.get("classifications", []))
            ):
                return False
            if excluded.get("austria_cn8") and geo == "AT" and cn_digits == 8:
                return False
        return True

    if source_id in {
        "ecb",
        "dst",
        "ep_opendata",
        "eea",
        "oecd",
        "ted",
        "transparency_register",
        "eu_sanctions",
        "ep_tobacco_measures",
        "ep_indonesia_agreements",
        "central_banks",
    }:
        return True

    if source_id == "entsoe":
        article_id = (article or dataset.get("article") or "").lower()
        doc_type = (document_type or dataset.get("document_type") or "").upper()
        item = data_item if data_item is not None else dataset.get("data_item")
        if article_id in ENTSOE_BLOCKED_ARTICLES or doc_type in ENTSOE_BLOCKED_DOCUMENT_TYPES:
            return False
        if dataset.get("cc_by") is False:
            return False
        if article_id and article_id not in ENTSOE_CC_BY_ARTICLES:
            return False
        if _entsoe_geo_blocked(geo_code) or _entsoe_geo_blocked(in_domain) or _entsoe_geo_blocked(
            out_domain
        ):
            return False
        connector = (interconnector or "").strip().upper()
        if connector in ENTSOE_EXCLUDED_INTERCONNECTORS:
            return False
        ua_involved = "UA" in {
            geo_iso2(geo_code or ""),
            geo_iso2(in_domain or ""),
            geo_iso2(out_domain or ""),
        }
        if ua_involved and item in ENTSOE_UA_EXCLUDED_ITEMS:
            return False
        return True

    return False
