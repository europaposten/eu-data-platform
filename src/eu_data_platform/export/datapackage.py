"""Generate a Frictionless Data Package describing every Gold mart."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.export.catalog import duckdb_type_name, utc_now
from eu_data_platform.licenses.rules import load_registry
from eu_data_platform.storage.backend import get_storage
from eu_data_platform.warehouse import GOLD_TABLES, gold_frame

DATAPACKAGE_RELATIVE = "catalog/datapackage.json"
DATAPACKAGE_NAME = "eu-data-platform-gold"

FRICTIONLESS_TYPES = {
    "VARCHAR": "string",
    "STRING": "string",
    "BOOLEAN": "boolean",
    "INTEGER": "integer",
    "BIGINT": "integer",
    "DOUBLE": "number",
    "FLOAT": "number",
    "DATE": "date",
    "TIMESTAMP": "datetime",
}

GOLD_SOURCE_IDS: dict[str, list[str]] = {
    "eu_macro_panel": ["central_banks", "eurostat", "ecb", "dst", "eea", "oecd"],
    "eu_parliament_votes": ["ep_opendata"],
    "eu_energy_flows": ["entsoe"],
    "ted_dk_eu_tenders": ["ted"],
    "ted_procurement_summary": ["ted"],
    "eu_lobby_register_summary": ["transparency_register"],
    "eu_sanctions_summary": ["eu_sanctions"],
    "eu_tobacco_measures": ["ep_tobacco_measures"],
    "eu_indonesia_agreements": ["ep_indonesia_agreements"],
    "eu_indonesia_tariff_lines": ["ep_indonesia_agreements"],
    "news_signals": ["eurostat", "ted", "transparency_register", "eu_sanctions"],
    "dim_country": [],
    "dim_organization": ["transparency_register", "ted", "eu_sanctions"],
    "bridge_org_signals": ["transparency_register", "ted", "eu_sanctions"],
}

NON_COMMERCIAL_EXCLUSIONS: dict[str, list[dict[str, str]]] = {
    "eu_energy_flows": [
        {
            "code": "ENTSO-E-A44",
            "article": "12.1.d",
            "document_type": "A44",
            "reason": (
                "Day-ahead electricity prices are outside the ENTSO-E CC BY 4.0 list "
                "and never enter published Gold tables."
            ),
        }
    ],
    "eu_macro_panel": [
        {
            "code": "EUROSTAT-TRADE-CH-LI",
            "reason": "Swiss and Liechtenstein trade rows stay out of published Gold.",
        }
    ],
}


def local_datapackage_path(settings: Settings | None = None) -> Path:
    settings = settings or load_settings()
    return settings.warehouse_path.parent / "catalog" / "datapackage.json"


def _frictionless_type(dtype: Any) -> str:
    mapped = duckdb_type_name(str(dtype))
    return FRICTIONLESS_TYPES.get(mapped, "string")


def _source_entries(source_ids: list[str]) -> list[dict[str, Any]]:
    registry = load_registry()
    entries = []
    for source_id in source_ids:
        source = registry["sources"][source_id]
        entries.append(
            {
                "title": source.get("source_name") or source_id,
                "path": source.get("homepage"),
                "source_id": source_id,
                "license_id": source["license_id"],
                "flow_down_required": bool(source.get("flow_down_required", False)),
            }
        )
    return entries


def _resource_for(name: str, settings: Settings) -> dict[str, Any]:
    frame = gold_frame(name, settings)
    fields = []
    for column, dtype in frame.dtypes.items():
        fields.append(
            {
                "name": str(column),
                "type": _frictionless_type(dtype),
                "description": str(column).replace("_", " "),
            }
        )
    licenses = []
    attributions = []
    if not frame.empty:
        if "_license_id" in frame.columns:
            licenses = sorted({str(value) for value in frame["_license_id"].dropna().unique()})
        if "_source_attribution" in frame.columns:
            attributions = sorted(
                {str(value) for value in frame["_source_attribution"].dropna().unique()}
            )
    source_ids = GOLD_SOURCE_IDS.get(name, [])
    exclusions = NON_COMMERCIAL_EXCLUSIONS.get(name, [])
    return {
        "name": name,
        "path": f"gold/{name}.json",
        "profile": "tabular-data-resource",
        "mediatype": "application/json",
        "encoding": "utf-8",
        "schema": {"fields": fields, "missingValues": [""]},
        "licenses": [
            {"name": license_id, "path": "https://api.europaposten.dk/docs#licenses"}
            for license_id in licenses
        ],
        "sources": _source_entries(source_ids),
        "_license_id": licenses,
        "_source_attribution": attributions[:12],
        "non_commercial_exclusions": exclusions,
        "row_count": int(len(frame)),
        "open_access": True,
    }


def build_datapackage(settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or load_settings()
    resources = [_resource_for(name, settings) for name in GOLD_TABLES]
    return {
        "profile": "tabular-data-package",
        "name": DATAPACKAGE_NAME,
        "title": "eu_data_platform Gold marts",
        "description": (
            "Machine-readable schema, upstream attribution, license identifiers and "
            "non-commercial exclusion flags for every published Gold table."
        ),
        "homepage": "https://api.europaposten.dk",
        "created": utc_now(),
        "licenses": [
            {
                "name": "Apache-2.0",
                "path": "https://www.apache.org/licenses/LICENSE-2.0",
                "title": "Apache License 2.0 for platform source code",
            }
        ],
        "resources": resources,
        "exclusions": {
            "entsoe_day_ahead_prices": {
                "article": "12.1.d",
                "document_type": "A44",
                "published_in_gold": False,
            }
        },
    }


def export_datapackage(settings: Settings | None = None) -> dict[str, str]:
    settings = settings or load_settings()
    payload = build_datapackage(settings)
    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    local_path = local_datapackage_path(settings)
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(raw)
    storage = get_storage(settings)
    written = {
        "local": str(local_path),
        "lake": storage.write_bytes(DATAPACKAGE_RELATIVE, raw),
    }
    if settings.storage == "s3":
        written["r2_root"] = storage.write_bytes("datapackage.json", raw)
    return written
