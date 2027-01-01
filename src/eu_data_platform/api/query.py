"""Gold mart catalog and filtered reads from DuckDB or Delta on local disk / R2."""

from __future__ import annotations

import io
import json
from datetime import UTC, datetime
from typing import Any

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.licenses.rules import load_registry
from eu_data_platform.storage.backend import get_storage
from eu_data_platform.warehouse import GOLD_TABLES, gold_frame, warehouse_ready

MART_META: dict[str, dict[str, Any]] = {
    "eu_macro_panel": {
        "description": (
            "Open macro panel for Denmark, EU-27, EFTA, candidate countries "
            "and EU aggregates across Eurostat, ECB, DST, EEA and OECD."
        ),
        "sources": ["central_banks", "eurostat", "ecb", "dst", "eea", "oecd"],
        "filters": [
            "geo",
            "dataset_code",
            "indicator",
            "source_id",
            "date_from",
            "date_to",
            "limit",
            "offset",
            "format",
        ],
        "geo_columns": ["geo_code", "geo_iso2", "country_code"],
        "date_columns": ["period_start", "period"],
    },
    "eu_parliament_votes": {
        "description": (
            "European Parliament plenary votes with Danish MEP vote splits and "
            "party-discipline scores from the Open Data Portal."
        ),
        "sources": ["ep_opendata"],
        "filters": ["date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": [],
        "date_columns": ["vote_date"],
    },
    "eu_energy_flows": {
        "description": (
            "ENTSO-E CC BY 4.0 energy series: physical flows, "
            "day-ahead load forecasts and imbalance prices. Day-ahead prices are excluded."
        ),
        "sources": ["entsoe"],
        "filters": ["geo", "date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": ["geo_code", "geo_iso2", "in_domain", "out_domain"],
        "date_columns": ["period_start", "period"],
    },
    "ted_dk_eu_tenders": {
        "description": (
            "Recent high-value EU and Danish public procurement notices from the "
            "TED Search API, including buyer, CPV code and estimated value."
        ),
        "sources": ["ted"],
        "filters": ["geo", "date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": ["geo_iso2", "buyer_country"],
        "date_columns": ["publication_date"],
    },
    "ted_procurement_summary": {
        "description": (
            "TED procurement summary by buyer country and CPV division, with notice "
            "counts and estimated-value totals for Danish and EU tenders."
        ),
        "sources": ["ted"],
        "filters": ["geo", "date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": ["geo_iso2", "buyer_country"],
        "date_columns": ["latest_publication_date"],
    },
    "eu_lobby_register_summary": {
        "description": (
            "EU Transparency Register organisations with country, category, declared "
            "lobby spend, FTEs and European Parliament accreditations."
        ),
        "sources": ["transparency_register"],
        "filters": ["geo", "date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": ["country_code"],
        "date_columns": ["last_update_date", "registration_date"],
    },
    "eu_sanctions_summary": {
        "description": (
            "EU financial sanctions summary by programme and entity type, including "
            "listing counts and additions in the last 90 days."
        ),
        "sources": ["eu_sanctions"],
        "filters": ["geo", "date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": [],
        "date_columns": ["latest_listed_on"],
    },
    "eu_tobacco_measures": {
        "description": (
            "Tobacco and nicotine measures per country: minimum sales age, plain "
            "packaging, vape flavour bans, retail display bans and generational "
            "sales bans for the EU-27 and the United Kingdom."
        ),
        "sources": ["ep_tobacco_measures"],
        "filters": ["geo", "date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": ["country_code"],
        "date_columns": ["generational_cutoff", "in_force_from", "_access_date"],
    },
    "eu_indonesia_agreements": {
        "description": (
            "EU-Indonesia CEPA and IPA: signature date, provisional application, "
            "European Parliament consent votes and the 2025 bilateral trade figures."
        ),
        "sources": ["ep_indonesia_agreements"],
        "filters": ["date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": [],
        "date_columns": [
            "signed_on",
            "provisional_application_from",
            "entry_into_force",
            "ep_consent_date",
            "negotiations_concluded",
            "indonesia_leaves_gsp_on",
            "_access_date",
        ],
    },
    "eu_indonesia_tariff_lines": {
        "description": (
            "EU-Indonesia CEPA tariff schedule: share of tariff lines made duty-free "
            "on day one and in the final state, per direction of trade."
        ),
        "sources": ["ep_indonesia_agreements"],
        "filters": ["date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": [],
        "date_columns": ["_access_date"],
    },
    "news_signals": {
        "description": (
            "Structured Danish news signals derived from the open macro panel, "
            "TED procurement, the EU Transparency Register and EU sanctions listings, "
            "with rank extremes, standard-deviation breaks, quarterly shifts and revisions."
        ),
        "sources": ["eurostat", "ted", "transparency_register", "eu_sanctions"],
        "filters": ["geo", "date_from", "date_to", "limit", "offset", "format"],
        "geo_columns": ["geo_code"],
        "date_columns": ["period"],
    },
    "dim_country": {
        "description": (
            "Unified European geography dimension mapping ISO-2, ISO-3, Eurostat geo, "
            "NUTS-0 and ENTSO-E EIC area codes."
        ),
        "sources": [],
        "filters": ["geo", "limit", "offset", "format"],
        "geo_columns": ["iso2", "iso3", "eurostat_geo", "nuts0", "country_key"],
        "date_columns": [],
    },
    "dim_organization": {
        "description": (
            "Cross-source organisation dimension resolved with deterministic normalised-name "
            "matching across the Transparency Register, TED buyers and EU sanctions."
        ),
        "sources": ["transparency_register", "ted", "eu_sanctions"],
        "filters": ["geo", "limit", "offset", "format"],
        "geo_columns": ["country_code"],
        "date_columns": [],
    },
    "bridge_org_signals": {
        "description": (
            "Bridge linking resolved organisations to lobby spend, TED tenders and sanctions "
            "listings where deterministic matches exist."
        ),
        "sources": ["transparency_register", "ted", "eu_sanctions"],
        "filters": ["geo", "limit", "offset", "format"],
        "geo_columns": ["country_code"],
        "date_columns": [],
    },
}

HEADLINE_EN = {
    "rank_extreme": "Denmark sits at the EU extreme for {indicator} in {period}",
    "stddev_break": (
        "Denmark moved more than two standard deviations from the 12-month mean for {indicator}"
    ),
    "quarterly_shift": "The largest quarterly shift in Danish GDP growth landed in {period}",
    "data_revision": "Eurostat revised {indicator} for {geo_code} in {period}",
    "ted_dk_tender": "Largest recent Danish TED tender in {period}",
    "ted_high_value": "Largest recent EU TED tender in {period}",
    "ted_sector_spike": "TED CPV division with the most recent notices in {period}",
    "lobby_top_spender": "Highest declared EU lobbying spend in the Transparency Register",
    "lobby_dk_org": "Danish organisation registered in the EU Transparency Register",
    "sanctions_regime": "Largest EU sanctions programme by listing count",
    "sanctions_recent": "EU sanctions programme with the most additions in the last 90 days",
}


def json_records(frame: pd.DataFrame) -> list[dict[str, Any]]:
    return json.loads(frame.to_json(orient="records", date_format="iso"))


def _freshness(frame: pd.DataFrame) -> str | None:
    for column in (
        "_ingested_at",
        "detected_at",
        "_access_date",
        "vote_date",
        "publication_date",
        "latest_publication_date",
        "last_update_date",
        "latest_listed_on",
        "period",
    ):
        if column in frame.columns and not frame.empty:
            value = frame[column].dropna()
            if not value.empty:
                return str(value.max())
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def license_headers(frame: pd.DataFrame) -> dict[str, str]:
    licenses = []
    flow_down = False
    if not frame.empty:
        if "_license_id" in frame.columns:
            licenses = sorted({str(value) for value in frame["_license_id"].dropna().unique()})
        if "_flow_down_required" in frame.columns:
            flow_down = bool(frame["_flow_down_required"].fillna(False).astype(bool).any())
        elif "source_id" in frame.columns:
            flow_down = bool((frame["source_id"] == "oecd").any())
    return {
        "X-Data-License": ",".join(licenses) if licenses else "open-data",
        "X-Flow-Down-Required": "true" if flow_down else "false",
    }


def load_mart(name: str, settings: Settings | None = None) -> pd.DataFrame:
    if name not in GOLD_TABLES:
        raise KeyError(name)
    settings = settings or load_settings()
    if not warehouse_ready(settings):
        raise RuntimeError("Warehouse is not ready")
    return gold_frame(name, settings)


def filter_mart(
    frame: pd.DataFrame,
    name: str,
    *,
    geo: str | None = None,
    dataset_code: str | None = None,
    indicator: str | None = None,
    source_id: str | None = None,
    date_from: str | None = None,
    date_to: str | None = None,
    limit: int = 1000,
    offset: int = 0,
) -> pd.DataFrame:
    meta = MART_META[name]
    filtered = frame
    if geo:
        geo_value = geo.strip()
        masks = []
        for column in meta["geo_columns"]:
            if column in filtered.columns:
                masks.append(filtered[column].astype(str).str.upper() == geo_value.upper())
        if masks:
            combined = masks[0]
            for mask in masks[1:]:
                combined = combined | mask
            filtered = filtered[combined]
        elif name == "eu_parliament_votes" and geo_value.upper() not in {"EU", "EU27", "EP"}:
            filtered = filtered.iloc[0:0]
    for column, value in (
        ("dataset_code", dataset_code),
        ("indicator", indicator),
        ("source_id", source_id),
    ):
        if value and column in filtered.columns:
            filtered = filtered[filtered[column].astype(str).str.upper() == value.strip().upper()]
    date_column = next(
        (column for column in meta["date_columns"] if column in filtered.columns),
        None,
    )
    if date_column and (date_from or date_to):
        series = filtered[date_column].astype(str)
        if date_from:
            filtered = filtered[series >= date_from]
            series = filtered[date_column].astype(str)
        if date_to:
            filtered = filtered[series <= date_to]
    if offset:
        filtered = filtered.iloc[offset:]
    if limit is not None:
        filtered = filtered.iloc[: max(limit, 0)]
    return filtered.reset_index(drop=True)


def source_status_report(settings: Settings | None = None) -> dict[str, Any]:
    """Latest per-source health written by the pipeline, or an empty report."""
    settings = settings or load_settings()
    local = settings.warehouse_path.parent / "source_status.json"
    if local.exists():
        try:
            return json.loads(local.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            pass
    try:
        storage = get_storage(settings)
        return storage.read_json("status/source_status.json")
    except Exception:
        return {}


def _mart_source_health(mart_name: str, report: dict[str, Any]) -> dict[str, Any]:
    by_source = {item["source_id"]: item for item in report.get("sources", [])}
    states = {
        source_id: by_source[source_id]["status"]
        for source_id in MART_META[mart_name]["sources"]
        if source_id in by_source
    }
    stale_warnings = [
        source_id
        for source_id in states
        if by_source[source_id].get("status") == "stale"
        and by_source[source_id].get("severity") == "warning"
    ]
    stale_failures = [
        source_id
        for source_id in states
        if by_source[source_id].get("status") == "stale"
        and by_source[source_id].get("severity") == "error"
    ]
    if not states:
        health = "unknown"
    elif stale_failures or any(state == "missing" for state in states.values()):
        health = "stale"
    elif stale_warnings or any(state == "stale" for state in states.values()):
        health = "stale"
    elif any(state == "degraded" for state in states.values()):
        health = "degraded"
    else:
        health = "ok"
    return {
        "status": health,
        "severity": "error" if stale_failures else ("warning" if stale_warnings else None),
        "warning_sources": stale_warnings,
        "failed_sources": stale_failures,
        "sources": states,
    }


def catalog_payload(settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or load_settings()
    registry = load_registry()
    marts = []
    status_report = source_status_report(settings)
    for name in GOLD_TABLES:
        meta = MART_META[name]
        try:
            frame = load_mart(name, settings)
        except Exception:
            frame = pd.DataFrame()
        licenses = []
        flow_down = "oecd" in meta["sources"]
        if not frame.empty:
            if "_license_id" in frame.columns:
                licenses = sorted({str(value) for value in frame["_license_id"].dropna().unique()})
            if "_flow_down_required" in frame.columns:
                flow_down = bool(frame["_flow_down_required"].fillna(False).astype(bool).any())
        source_licenses = {
            source_id: registry["sources"][source_id]["license_id"] for source_id in meta["sources"]
        }
        marts.append(
            {
                "mart": name,
                "description": meta["description"],
                "source": meta["sources"],
                "license": licenses or sorted(set(source_licenses.values())),
                "source_licenses": source_licenses,
                "flow_down_required": bool(flow_down or "oecd" in meta["sources"]),
                "row_count": int(len(frame)),
                "freshness": _freshness(frame) if not frame.empty else None,
                "source_health": _mart_source_health(name, status_report),
                "filters": meta["filters"],
                "open_access": True,
            }
        )
    return {
        "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "storage": settings.storage,
        "lake_uri": settings.lake_uri,
        "marts": marts,
        "source_status": {
            "overall": status_report.get("overall", "unknown"),
            "generated_at": status_report.get("generated_at"),
            "degraded_sources": status_report.get("degraded_sources", []),
            "stale_warnings": status_report.get("stale_warnings", []),
            "stale_failures": status_report.get("stale_failures", []),
        },
        "sources": [
            {
                "source_id": source_id,
                "license_id": source["license_id"],
                "commercial_reuse": source.get("commercial_reuse", False),
                "flow_down_required": bool(source.get("flow_down_required", False)),
            }
            for source_id, source in registry["sources"].items()
        ],
    }


def serialize_mart(frame: pd.DataFrame, fmt: str) -> tuple[bytes, str]:
    if fmt == "json":
        payload = json.dumps(json_records(frame), ensure_ascii=False).encode("utf-8")
        return payload, "application/json"
    if fmt == "csv":
        return frame.to_csv(index=False).encode("utf-8"), "text/csv"
    if fmt == "parquet":
        buffer = io.BytesIO()
        pq.write_table(pa.Table.from_pandas(frame, preserve_index=False), buffer)
        return buffer.getvalue(), "application/vnd.apache.parquet"
    raise ValueError(fmt)


def english_headline(row: dict[str, Any]) -> str:
    template = HEADLINE_EN.get(str(row.get("signal_type")), "{indicator} {period}")
    return template.format(
        indicator=row.get("indicator") or "indicator",
        period=row.get("period") or "",
        geo_code=row.get("geo_code") or "",
    )


def latest_signals(settings: Settings | None = None) -> dict[str, Any]:
    frame = load_mart("news_signals", settings)
    rows = json_records(frame)
    enriched = []
    for row in rows:
        item = dict(row)
        item["headline_en"] = english_headline(row)
        item["summary_da"] = row.get("headline_da")
        item["summary_en"] = item["headline_en"]
        enriched.append(item)
    high = sum(1 for row in enriched if row.get("severity") == "high")
    return {
        "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "count": len(enriched),
        "signals": enriched,
        "summary": {
            "da": (
                f"{len(enriched)} åbne nyhedssignaler, heraf {high} med høj alvor. "
                "Hvert signal bærer kilde, licens og tal."
            ),
            "en": (
                f"{len(enriched)} open news signals, including {high} high-severity items. "
                "Each signal carries source, license and figures."
            ),
        },
        "meta": {
            "attribution": " | ".join(
                sorted(
                    {
                        str(row.get("_source_attribution"))
                        for row in enriched
                        if row.get("_source_attribution")
                    }
                )
            ),
            "license": sorted(
                {str(row.get("_license_id")) for row in enriched if row.get("_license_id")}
            ),
            "flow_down_required": False,
        },
    }
