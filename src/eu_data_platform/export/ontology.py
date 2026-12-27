"""Export a machine-readable ontology summary for Gold entity dimensions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.export.catalog import json_safe_value, utc_now
from eu_data_platform.storage.backend import get_storage
from eu_data_platform.warehouse import gold_frame

ONTOLOGY_RELATIVE = "catalog/ontology.json"
ONTOLOGY_VERSION = "1.0.0"


def local_ontology_path(settings: Settings | None = None) -> Path:
    settings = settings or load_settings()
    return settings.warehouse_path.parent / "catalog" / "ontology.json"


def _sample(frame, limit: int = 8) -> list[dict[str, Any]]:
    rows = []
    for record in frame.head(limit).to_dict(orient="records"):
        rows.append({str(key): json_safe_value(value) for key, value in record.items()})
    return rows


def build_ontology(settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or load_settings()
    countries = gold_frame("dim_country", settings)
    organisations = gold_frame("dim_organization", settings)
    bridge = gold_frame("bridge_org_signals", settings)
    if organisations.empty:
        cross_source = organisations
    else:
        cross_source = organisations[organisations["source_count"] > 1]
    return {
        "ontology_version": ONTOLOGY_VERSION,
        "generated_at": utc_now(),
        "title": "eu_data_platform lightweight EU ontology",
        "description": (
            "Shared Gold dimensions that map European geography codes and resolve "
            "organisations across the Transparency Register, TED procurement and EU sanctions."
        ),
        "license": "Apache-2.0",
        "open_access": True,
        "endpoints": {
            "ontology": "/v1/ontology",
            "datapackage": "/v1/datapackage.json",
            "catalog": "/v1/catalog",
            "dim_country": "/v1/marts/dim_country",
            "dim_organization": "/v1/marts/dim_organization",
            "bridge_org_signals": "/v1/marts/bridge_org_signals",
        },
        "code_systems": [
            "ISO 3166-1 alpha-2",
            "ISO 3166-1 alpha-3",
            "Eurostat geo",
            "NUTS-0",
            "ENTSO-E EIC area",
        ],
        "match_policy": {
            "method": "deterministic_normalized_name_and_identifier",
            "fuzzy_matching": False,
            "country_conflict": "do_not_merge",
            "minimum_confidence_for_cross_source": 0.80,
            "confidence": {
                "single_source": 1.0,
                "normalized_name_and_country": 0.95,
                "normalized_name_missing_country": 0.80,
            },
        },
        "entities": [
            {
                "name": "dim_country",
                "full_name": "eu_data_platform.gold.dim_country",
                "row_count": int(len(countries)),
                "primary_key": "country_key",
                "join_keys": ["iso2", "iso3", "eurostat_geo", "nuts0", "entsoe_eic_codes"],
                "sample_rows": _sample(countries),
            },
            {
                "name": "dim_organization",
                "full_name": "eu_data_platform.gold.dim_organization",
                "row_count": int(len(organisations)),
                "cross_source_matches": int(len(cross_source)),
                "primary_key": "org_id",
                "join_keys": ["org_id", "normalized_name", "country_code"],
                "sample_rows": _sample(organisations),
            },
        ],
        "relationships": [
            {
                "name": "bridge_org_signals",
                "full_name": "eu_data_platform.gold.bridge_org_signals",
                "row_count": int(len(bridge)),
                "from": "dim_organization.org_id",
                "to": [
                    "eu_lobby_register_summary.organisation_id",
                    "ted_dk_eu_tenders.notice_id",
                    "sanctions listings via source_record_id",
                ],
                "signal_types": ["lobby_spend", "ted_tender", "sanctions_listing"],
                "sample_rows": _sample(bridge),
            }
        ],
    }


def export_ontology(settings: Settings | None = None) -> dict[str, str]:
    settings = settings or load_settings()
    payload = build_ontology(settings)
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    local_path = local_ontology_path(settings)
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(raw)
    storage = get_storage(settings)
    written = {"local": str(local_path), "lake": storage.write_bytes(ONTOLOGY_RELATIVE, raw)}
    return written
