"""Inspect Bronze/Silver/Gold tables and export a Unity Catalog-style manifest."""

from __future__ import annotations

import json
import math
import re
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import pyarrow as pa

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.licenses.rules import load_registry
from eu_data_platform.storage.backend import LakeStorage, get_storage
from eu_data_platform.warehouse import GOLD_TABLES, SILVER_TABLES, connect

CATALOG_NAME = "eu_data_platform"
SAMPLE_ROW_LIMIT = 20
MAX_STRING_CHARS = 240
MANIFEST_RELATIVE = "catalog/manifest.json"

SCHEMA_DESCRIPTIONS = {
    "bronze": (
        "Raw official payloads landed from Eurostat, ECB, DST, EP, EEA, OECD, "
        "ENTSO-E, TED, the Transparency Register and EU sanctions."
    ),
    "silver": "Typed, license-stamped observations plus dbt staging views used by the Gold marts.",
        "gold": (
            "Open Gold marts and ontology dimensions published to the REST API, "
            "Delta Sharing and Europaposten."
        ),
}

JOIN_KEY_NAMES = {
    "geo_iso2",
    "geo_code",
    "country_code",
    "period",
    "vote_id",
    "vote_date",
    "organisation_id",
    "programme",
    "notice_id",
    "series_id",
    "mep_id",
    "sitting_id",
    "_source_id",
    "_license_id",
    "source_id",
    "dataset_code",
    "_dataset_code",
}

SILVER_SOURCES: dict[str, list[str]] = {
    "macro_observations": ["central_banks", "eurostat", "ecb", "dst", "eea", "oecd"],
    "energy_observations": ["entsoe"],
    "parliament_meps": ["ep_opendata"],
    "parliament_votes": ["ep_opendata"],
    "parliament_member_votes": ["ep_opendata"],
    "ted_notices": ["ted"],
    "lobby_organisations": ["transparency_register"],
    "sanctions_entities": ["eu_sanctions"],
}

STAGING_FROM_SILVER = {
    "stg_macro_observations": "macro_observations",
    "stg_energy_observations": "energy_observations",
    "stg_parliament_meps": "parliament_meps",
    "stg_parliament_votes": "parliament_votes",
    "stg_parliament_member_votes": "parliament_member_votes",
    "stg_ted_notices": "ted_notices",
    "stg_lobby_organisations": "lobby_organisations",
    "stg_sanctions_entities": "sanctions_entities",
}

GOLD_UPSTREAM: dict[str, list[str]] = {
    "eu_macro_panel": ["eu_data_platform.silver.stg_macro_observations"],
    "eu_parliament_votes": [
        "eu_data_platform.silver.stg_parliament_votes",
        "eu_data_platform.silver.stg_parliament_member_votes",
        "eu_data_platform.silver.stg_parliament_meps",
    ],
    "eu_energy_flows": ["eu_data_platform.silver.stg_energy_observations"],
    "ted_dk_eu_tenders": ["eu_data_platform.silver.stg_ted_notices"],
    "ted_procurement_summary": ["eu_data_platform.gold.ted_dk_eu_tenders"],
    "eu_lobby_register_summary": ["eu_data_platform.silver.stg_lobby_organisations"],
    "eu_sanctions_summary": ["eu_data_platform.silver.stg_sanctions_entities"],
    "eu_tobacco_measures": ["eu_data_platform.gold.eu_tobacco_measures_raw"],
    "eu_indonesia_agreements": ["eu_data_platform.gold.eu_indonesia_agreements_raw"],
    "eu_indonesia_tariff_lines": ["eu_data_platform.gold.eu_indonesia_tariff_lines_raw"],
    "news_signals": [
        "eu_data_platform.gold.eu_macro_panel",
        "eu_data_platform.silver.int_eu27_members",
        "eu_data_platform.gold.ted_dk_eu_tenders",
        "eu_data_platform.gold.eu_lobby_register_summary",
        "eu_data_platform.gold.eu_sanctions_summary",
    ],
    "dim_country": ["eu_data_platform.gold.country_codes"],
    "dim_organization": ["eu_data_platform.silver.int_org_source_records"],
    "bridge_org_signals": [
        "eu_data_platform.gold.dim_organization",
        "eu_data_platform.silver.int_org_source_records",
    ],
}

GOLD_SOURCES: dict[str, list[str]] = {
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

GOLD_DESCRIPTIONS: dict[str, str] = {
    "eu_macro_panel": (
        "Commercial macro panel for Denmark, EU-27, EFTA, candidate countries "
        "and EU aggregates across Eurostat, ECB, DST, EEA and OECD."
    ),
    "eu_parliament_votes": (
        "European Parliament plenary votes with Danish MEP vote splits and "
        "party-discipline scores from the Open Data Portal."
    ),
    "eu_energy_flows": (
        "Commercially cleared ENTSO-E CC BY 4.0 energy series: physical flows, "
        "day-ahead load forecasts and imbalance prices. Day-ahead prices are excluded."
    ),
    "ted_dk_eu_tenders": (
        "Recent high-value EU and Danish public procurement notices from the "
        "TED Search API, including buyer, CPV code and estimated value."
    ),
    "ted_procurement_summary": (
        "TED procurement summary by buyer country and CPV division, with notice "
        "counts and estimated-value totals for Danish and EU tenders."
    ),
    "eu_lobby_register_summary": (
        "EU Transparency Register organisations with country, category, declared "
        "lobby spend, FTEs and European Parliament accreditations."
    ),
    "eu_sanctions_summary": (
        "EU financial sanctions summary by programme and entity type, including "
        "listing counts and additions in the last 90 days."
    ),
    "eu_tobacco_measures": (
        "Tobacco and nicotine measures per country: minimum sales age, plain "
        "packaging, vape flavour bans, retail display bans and generational "
        "sales bans for the EU-27 and the United Kingdom."
    ),
    "eu_indonesia_agreements": (
        "EU-Indonesia CEPA and IPA: signature date, provisional application, "
        "European Parliament consent votes and the 2025 bilateral trade figures."
    ),
    "eu_indonesia_tariff_lines": (
        "EU-Indonesia CEPA tariff schedule: share of tariff lines made duty-free "
        "on day one and in the final state, per direction of trade."
    ),
    "news_signals": (
        "Structured Danish news signals derived from the commercial macro panel, "
        "TED procurement, the EU Transparency Register and EU sanctions listings."
    ),
    "dim_country": (
        "Unified European geography dimension mapping ISO-2, ISO-3, Eurostat geo, "
        "NUTS-0 and ENTSO-E EIC area codes."
    ),
    "dim_organization": (
        "Cross-source organisation dimension resolved with deterministic normalised-name "
        "matching across the Transparency Register, TED buyers and EU sanctions."
    ),
    "bridge_org_signals": (
        "Bridge linking resolved organisations to lobby spend, TED tenders and sanctions "
        "listings where deterministic matches exist."
    ),
}

SILVER_DESCRIPTIONS: dict[str, str] = {
    "macro_observations": (
        "Typed macro observations from Eurostat, ECB, DST, EEA and OECD, including license flags."
    ),
    "energy_observations": "Typed ENTSO-E energy observations with commercial-eligibility flags.",
    "parliament_meps": "European Parliament members with country and political group.",
    "parliament_votes": "European Parliament plenary votes.",
    "parliament_member_votes": "MEP-level vote positions for plenary roll-calls.",
    "ted_notices": "TED procurement notices with buyer country, CPV and estimated value.",
    "lobby_organisations": (
        "EU Transparency Register organisations with spend and accreditation fields."
    ),
    "sanctions_entities": "EU sanctions entities with programme, type and listing date.",
    "stg_macro_observations": "dbt staging view over silver.macro_observations.",
    "stg_energy_observations": "dbt staging view over silver.energy_observations.",
    "stg_parliament_meps": "dbt staging view over silver.parliament_meps.",
    "stg_parliament_votes": "dbt staging view over silver.parliament_votes.",
    "stg_parliament_member_votes": "dbt staging view over silver.parliament_member_votes.",
    "stg_ted_notices": "dbt staging view over silver.ted_notices.",
    "stg_lobby_organisations": "dbt staging view over silver.lobby_organisations.",
    "stg_sanctions_entities": "dbt staging view over silver.sanctions_entities.",
    "int_eu27_members": "EU-27 ISO2 member list used by news_signals ranking.",
    "int_org_source_records": (
        "Normalised organisation records from the Transparency Register, "
        "TED buyers and EU sanctions."
    ),
}

COLUMN_COMMENTS: dict[str, str] = {
    "series_id": "Stable series identifier.",
    "source_id": "Upstream source identifier.",
    "dataset_code": "Publisher dataset code.",
    "indicator": "Harmonised indicator name.",
    "geo_code": "Publisher geography code.",
    "geo_iso2": "ISO 3166-1 alpha-2 geography, when available.",
    "country_code": "ISO country code.",
    "period": "Observation period.",
    "obs_value": "Published observation value.",
    "vote_id": "European Parliament vote identifier.",
    "organisation_id": "Transparency Register organisation identifier.",
    "org_id": "Resolved organisation identifier.",
    "iso2": "ISO 3166-1 alpha-2 country code.",
    "iso3": "ISO 3166-1 alpha-3 country code.",
    "eurostat_geo": "Eurostat geography code.",
    "nuts0": "NUTS-0 country code.",
    "match_confidence": "Deterministic match confidence between 0 and 1.",
    "normalized_name": "Lowercased organisation name used for exact matching.",
    "notice_id": "TED notice identifier.",
    "programme": "EU sanctions programme code.",
    "region": "Dataset region grouping: eu27 or uk.",
    "age_limit": (
        "Statutory minimum age for tobacco and nicotine sales, as published (may be a range)."
    ),
    "plain_packaging": "Plain packaging requirement: yes, no or partly.",
    "vape_flavour_ban": "Vape flavour ban: yes, no or partly.",
    "display_ban": "Retail display ban: yes, no or partly.",
    "generational_ban": "Generational sales ban: yes, no or partly.",
    "generational_cutoff": "Birth date from which sales are banned.",
    "in_force_from": "Date the generational sales ban took effect.",
    "agreement_code": "Agreement code: CEPA or IPA.",
    "agreement_name": "Full agreement name.",
    "status": (
        "Lifecycle status: provisional_application means the agreement applies before formal "
        "entry into force."
    ),
    "ep_votes_for": "European Parliament votes in favour at consent.",
    "duty_free_day_one_pct_lines": (
        "Share of tariff lines made duty-free on the first day of application, in per cent."
    ),
    "duty_free_final_pct_lines": (
        "Share of tariff lines made duty-free in the final state, in per cent."
    ),
    "_source_id": "Lineage source identifier.",
    "_license_id": "License identifier applied in Silver.",
    "_is_commercial_eligible": "True when the row may enter commercial Gold.",
    "_source_attribution": "Required source attribution line.",
    "payload_json": "Raw publisher payload, truncated in catalog samples.",
}


def utc_now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def sanitize_table_name(value: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", value.strip().lower())
    return cleaned.strip("_") or "table"


def bronze_dataset_table_name(source_id: str, dataset_code: str) -> str:
    return sanitize_table_name(f"{source_id}_{dataset_code}")


def full_name(schema: str, name: str) -> str:
    return f"{CATALOG_NAME}.{schema}.{name}"


def duckdb_type_name(raw: str) -> str:
    text = (raw or "VARCHAR").upper().strip('"')
    if text in {"NULL", "NONE", ""}:
        return "VARCHAR"
    mapping = {
        "STRING": "VARCHAR",
        "TEXT": "VARCHAR",
        "FLOAT": "FLOAT",
        "FLOAT4": "FLOAT",
        "REAL": "FLOAT",
        "FLOAT8": "DOUBLE",
        "DOUBLE PRECISION": "DOUBLE",
        "INT": "INTEGER",
        "INT4": "INTEGER",
        "INT8": "BIGINT",
        "LONG": "BIGINT",
        "BOOL": "BOOLEAN",
        "TIMESTAMP WITH TIME ZONE": "TIMESTAMP",
        "TIMESTAMPTZ": "TIMESTAMP",
        "TIMESTAMP_TZ": "TIMESTAMP",
        "DATETIME": "TIMESTAMP",
    }
    if text in mapping:
        return mapping[text]
    if text.startswith("DECIMAL") or text.startswith("NUMERIC"):
        return text
    if text.startswith("TIMESTAMP"):
        return "TIMESTAMP"
    return text.split("(")[0]


def json_safe_value(value: Any, *, max_chars: int = MAX_STRING_CHARS) -> Any:
    if value is None:
        return None
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            return None
        return value
    if isinstance(value, (int, bool)):
        return value
    if isinstance(value, Decimal):
        as_float = float(value)
        if math.isnan(as_float) or math.isinf(as_float):
            return None
        return as_float
    if value is pd.NaT:
        return None
    if isinstance(value, datetime):
        stamp = value if value.tzinfo else value.replace(tzinfo=UTC)
        return stamp.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, pd.Timestamp):
        if pd.isna(value):
            return None
        return json_safe_value(value.to_pydatetime(), max_chars=max_chars)
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    if isinstance(value, str):
        if len(value) > max_chars:
            return value[: max_chars - 1] + "…"
        return value
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if isinstance(value, dict):
        return {str(key): json_safe_value(item, max_chars=max_chars) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe_value(item, max_chars=max_chars) for item in value]
    return json_safe_value(str(value), max_chars=max_chars)


def _column_comment(name: str) -> str:
    if name in COLUMN_COMMENTS:
        return COLUMN_COMMENTS[name]
    return name.replace("_", " ").strip().capitalize() + "."


def _join_key_value(name: str, shared: set[str]) -> bool | str:
    if name in JOIN_KEY_NAMES or name in shared:
        return name
    return False


def _storage_path(schema: str, name: str, fmt: str) -> str:
    if schema == "gold":
        suffix = "json" if fmt == "JSON" else "parquet"
        return f"r2://eu-data-lake/gold/{name}.{suffix}"
    if schema == "silver":
        if name.startswith("stg_") or name.startswith("int_"):
            return f"r2://eu-data-lake/warehouse/{schema}/{name}"
        return f"r2://eu-data-lake/silver/{name}"
    if name == "raw_payloads":
        return "r2://eu-data-lake/bronze/raw_payloads"
    return f"r2://eu-data-lake/bronze/{name}"


def _api_endpoint(schema: str, name: str) -> str | None:
    if schema == "gold" and name in GOLD_TABLES:
        return f"/v1/marts/{name}"
    return None


def _table_payload(
    *,
    schema: str,
    name: str,
    table_type: str,
    fmt: str,
    description: str,
    sources: list[str],
    upstream: list[str],
    columns: list[dict[str, Any]],
    row_count: int,
    sample_rows: list[dict[str, Any]],
    updated_at: str,
    shared_keys: set[str],
) -> dict[str, Any]:
    typed_columns = []
    for column in columns:
        col_name = str(column["name"])
        typed_columns.append(
            {
                "name": col_name,
                "type": duckdb_type_name(str(column.get("type") or "VARCHAR")),
                "nullable": bool(column.get("nullable", True)),
                "join_key": _join_key_value(col_name, shared_keys),
                "comment": column.get("comment") or _column_comment(col_name),
            }
        )
    return {
        "name": name,
        "schema": schema,
        "full_name": full_name(schema, name),
        "table_type": table_type,
        "format": fmt,
        "description": description,
        "sources": sources,
        "upstream": upstream,
        "downstream": [],
        "row_count": int(row_count),
        "column_count": len(typed_columns),
        "columns": typed_columns,
        "storage_path": _storage_path(schema, name, fmt),
        "api_endpoint": _api_endpoint(schema, name),
        "updated_at": updated_at,
        "sample_rows": sample_rows[:SAMPLE_ROW_LIMIT],
    }


def _records_from_frame(
    frame: pd.DataFrame,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
    columns = []
    for name, dtype in frame.dtypes.items():
        columns.append(
            {
                "name": str(name),
                "type": _pandas_type(dtype),
                "nullable": bool(frame[name].isna().any()) if len(frame) else True,
            }
        )
    sample = []
    for record in frame.head(SAMPLE_ROW_LIMIT).to_dict(orient="records"):
        sample.append({str(key): json_safe_value(value) for key, value in record.items()})
    return columns, sample, int(len(frame))


def _pandas_type(dtype: Any) -> str:
    text = str(dtype).lower()
    if "datetime" in text:
        return "TIMESTAMP"
    if text in {"bool", "boolean"}:
        return "BOOLEAN"
    if "int" in text:
        return "BIGINT"
    if "float" in text:
        return "DOUBLE"
    if "date" in text:
        return "DATE"
    return "VARCHAR"


def _duckdb_columns(con: duckdb.DuckDBPyConnection, schema: str, name: str) -> list[dict[str, Any]]:
    rows = con.execute(
        """
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_schema = ? AND table_name = ?
        ORDER BY ordinal_position
        """,
        [schema, name],
    ).fetchall()
    return [
        {
            "name": row[0],
            "type": duckdb_type_name(str(row[1])),
            "nullable": str(row[2]).upper() != "NO",
        }
        for row in rows
    ]


def _duckdb_table_exists(con: duckdb.DuckDBPyConnection, schema: str, name: str) -> bool:
    found = con.execute(
        """
        SELECT 1
        FROM information_schema.tables
        WHERE table_schema = ? AND table_name = ?
        """,
        [schema, name],
    ).fetchall()
    return bool(found)


def _inspect_duckdb_relation(
    con: duckdb.DuckDBPyConnection, schema: str, name: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int] | None:
    if not _duckdb_table_exists(con, schema, name):
        return None
    columns = _duckdb_columns(con, schema, name)
    row_count = int(con.execute(f'SELECT COUNT(*) FROM "{schema}"."{name}"').fetchone()[0])
    frame = con.execute(f'SELECT * FROM "{schema}"."{name}" LIMIT {SAMPLE_ROW_LIMIT}').fetch_df()
    _, sample, _ = _records_from_frame(frame)
    if not columns:
        columns, _, _ = _records_from_frame(frame)
    return columns, sample, row_count


def _inspect_delta(
    storage: LakeStorage, relative: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int] | None:
    if not storage.delta_exists(relative):
        return None
    table = storage.read_delta(relative)
    frame = table.to_pandas()
    columns = []
    for field in table.schema:
        columns.append(
            {
                "name": field.name,
                "type": _arrow_type(field.type),
                "nullable": field.nullable,
            }
        )
    _, sample, row_count = _records_from_frame(frame)
    return columns, sample, row_count


def _arrow_type(dtype: pa.DataType) -> str:
    text = str(dtype).lower()
    if pa.types.is_timestamp(dtype):
        return "TIMESTAMP"
    if pa.types.is_date(dtype):
        return "DATE"
    if pa.types.is_boolean(dtype):
        return "BOOLEAN"
    if pa.types.is_integer(dtype):
        return "BIGINT" if pa.types.is_int64(dtype) or pa.types.is_uint64(dtype) else "INTEGER"
    if pa.types.is_floating(dtype):
        return "DOUBLE"
    if "string" in text or "utf8" in text:
        return "VARCHAR"
    return duckdb_type_name(str(dtype))


def _bronze_tables(
    storage: LakeStorage, updated_at: str, shared_keys: set[str]
) -> list[dict[str, Any]]:
    inspected = _inspect_delta(storage, "bronze/raw_payloads")
    tables: list[dict[str, Any]] = []
    if inspected is None:
        return tables
    columns, sample, row_count = inspected
    frame = storage.read_delta("bronze/raw_payloads").to_pandas()
    source_series = frame["source_id"] if "source_id" in frame.columns else pd.Series(dtype=str)
    raw_sources = sorted({str(value) for value in source_series.dropna().unique()})
    tables.append(
        _table_payload(
            schema="bronze",
            name="raw_payloads",
            table_type="EXTERNAL",
            fmt="JSON",
            description=(
                "Combined Bronze Delta table of raw official payloads and ingestion metadata."
            ),
            sources=raw_sources or ["central_banks", "eurostat", "ecb", "dst", "eea", "oecd"],
            upstream=[],
            columns=columns,
            row_count=row_count,
            sample_rows=sample,
            updated_at=updated_at,
            shared_keys=shared_keys,
        )
    )

    grouped = frame.groupby(["source_id", "dataset_code"], dropna=False)
    registry = load_registry()
    known_sources = set(registry.get("sources", {}))
    for (source_id, dataset_code), group in grouped:
        source = str(source_id)
        dataset = str(dataset_code)
        name = bronze_dataset_table_name(source, dataset)
        group_columns, group_sample, group_count = _records_from_frame(group.reset_index(drop=True))
        tables.append(
            _table_payload(
                schema="bronze",
                name=name,
                table_type="EXTERNAL",
                fmt="JSON",
                description=f"Bronze payloads for {source} dataset {dataset}.",
                sources=[source] if source in known_sources or source else [source],
                upstream=[],
                columns=group_columns or columns,
                row_count=group_count,
                sample_rows=group_sample,
                updated_at=updated_at,
                shared_keys=shared_keys,
            )
        )
    tables.sort(key=lambda item: (item["name"] != "raw_payloads", item["name"]))
    return tables


def _silver_upstream(name: str, bronze_tables: list[dict[str, Any]]) -> list[str]:
    if name in STAGING_FROM_SILVER:
        return [full_name("silver", STAGING_FROM_SILVER[name])]
    if name == "int_eu27_members":
        return []
    sources = set(SILVER_SOURCES.get(name, []))
    upstream = [
        table["full_name"]
        for table in bronze_tables
        if table["name"] != "raw_payloads" and set(table["sources"]) & sources
    ]
    if not upstream and bronze_tables:
        upstream = [full_name("bronze", "raw_payloads")]
    return upstream


def _silver_tables(
    settings: Settings,
    storage: LakeStorage,
    bronze_tables: list[dict[str, Any]],
    updated_at: str,
    shared_keys: set[str],
) -> list[dict[str, Any]]:
    tables: list[dict[str, Any]] = []
    con = None
    if Path(settings.warehouse_path).exists():
        con = connect(settings)
    try:
        for name in SILVER_TABLES:
            inspected = None
            if con is not None:
                inspected = _inspect_duckdb_relation(con, "silver", name)
            if inspected is None:
                inspected = _inspect_delta(storage, f"silver/{name}")
            if inspected is None:
                continue
            columns, sample, row_count = inspected
            tables.append(
                _table_payload(
                    schema="silver",
                    name=name,
                    table_type="MANAGED",
                    fmt="PARQUET",
                    description=SILVER_DESCRIPTIONS.get(name, f"Silver table {name}."),
                    sources=SILVER_SOURCES.get(name, []),
                    upstream=_silver_upstream(name, bronze_tables),
                    columns=columns,
                    row_count=row_count,
                    sample_rows=sample,
                    updated_at=updated_at,
                    shared_keys=shared_keys,
                )
            )
        if con is not None:
            for staging_name, silver_name in STAGING_FROM_SILVER.items():
                inspected = _inspect_duckdb_relation(con, "staging", staging_name)
                if inspected is None:
                    continue
                columns, sample, row_count = inspected
                tables.append(
                    _table_payload(
                        schema="silver",
                        name=staging_name,
                        table_type="MANAGED",
                        fmt="PARQUET",
                        description=SILVER_DESCRIPTIONS.get(
                            staging_name, f"Staging view {staging_name}."
                        ),
                        sources=SILVER_SOURCES.get(silver_name, []),
                        upstream=[full_name("silver", silver_name)],
                        columns=columns,
                        row_count=row_count,
                        sample_rows=sample,
                        updated_at=updated_at,
                        shared_keys=shared_keys,
                    )
                )
            inspected = _inspect_duckdb_relation(con, "intermediate", "int_eu27_members")
            if inspected is not None:
                columns, sample, row_count = inspected
                tables.append(
                    _table_payload(
                        schema="silver",
                        name="int_eu27_members",
                        table_type="MANAGED",
                        fmt="PARQUET",
                        description=SILVER_DESCRIPTIONS["int_eu27_members"],
                        sources=[],
                        upstream=[],
                        columns=columns,
                        row_count=row_count,
                        sample_rows=sample,
                        updated_at=updated_at,
                        shared_keys=shared_keys,
                    )
                )
            inspected = _inspect_duckdb_relation(con, "intermediate", "int_org_source_records")
            if inspected is not None:
                columns, sample, row_count = inspected
                tables.append(
                    _table_payload(
                        schema="silver",
                        name="int_org_source_records",
                        table_type="MANAGED",
                        fmt="PARQUET",
                        description=SILVER_DESCRIPTIONS["int_org_source_records"],
                        sources=["transparency_register", "ted", "eu_sanctions"],
                        upstream=[
                            full_name("silver", "stg_lobby_organisations"),
                            full_name("silver", "stg_ted_notices"),
                            full_name("silver", "stg_sanctions_entities"),
                        ],
                        columns=columns,
                        row_count=row_count,
                        sample_rows=sample,
                        updated_at=updated_at,
                        shared_keys=shared_keys,
                    )
                )
    finally:
        if con is not None:
            con.close()
    tables.sort(key=lambda item: item["name"])
    return tables


def _gold_tables(
    settings: Settings,
    storage: LakeStorage,
    updated_at: str,
    shared_keys: set[str],
) -> list[dict[str, Any]]:
    tables: list[dict[str, Any]] = []
    con = None
    if Path(settings.warehouse_path).exists():
        con = connect(settings)
    try:
        for name in GOLD_TABLES:
            inspected = None
            if con is not None:
                inspected = _inspect_duckdb_relation(con, "gold", name)
            if inspected is None:
                inspected = _inspect_delta(storage, f"gold/{name}")
            if inspected is None:
                continue
            columns, sample, row_count = inspected
            tables.append(
                _table_payload(
                    schema="gold",
                    name=name,
                    table_type="MANAGED",
                    fmt="PARQUET",
                    description=GOLD_DESCRIPTIONS.get(name, f"Gold mart {name}."),
                    sources=GOLD_SOURCES.get(name, []),
                    upstream=GOLD_UPSTREAM.get(name, []),
                    columns=columns,
                    row_count=row_count,
                    sample_rows=sample,
                    updated_at=updated_at,
                    shared_keys=shared_keys,
                )
            )
    finally:
        if con is not None:
            con.close()
    return tables


def _collect_shared_keys(tables: list[dict[str, Any]]) -> set[str]:
    counts: dict[str, int] = {}
    for table in tables:
        names = {column["name"] for column in table.get("columns", [])}
        for name in names:
            counts[name] = counts.get(name, 0) + 1
    shared_ids = {
        name
        for name, count in counts.items()
        if count >= 2 and (name.endswith("_id") or name.endswith("_code"))
    }
    return JOIN_KEY_NAMES | shared_ids


def _apply_join_keys(tables: list[dict[str, Any]], shared_keys: set[str]) -> None:
    for table in tables:
        for column in table["columns"]:
            column["join_key"] = _join_key_value(column["name"], shared_keys)


def _apply_downstream(tables: list[dict[str, Any]]) -> None:
    by_full = {table["full_name"]: table for table in tables}
    for table in tables:
        table["downstream"] = []
    for table in tables:
        for upstream in table["upstream"]:
            parent = by_full.get(upstream)
            if parent is not None and table["full_name"] not in parent["downstream"]:
                parent["downstream"].append(table["full_name"])
    raw = by_full.get(full_name("bronze", "raw_payloads"))
    if raw is not None:
        for table in tables:
            if table["schema"] == "bronze" and table["name"] != "raw_payloads":
                if table["full_name"] not in raw["downstream"]:
                    raw["downstream"].append(table["full_name"])
                if raw["full_name"] not in table["upstream"]:
                    table["upstream"].append(raw["full_name"])
    for table in tables:
        table["downstream"] = sorted(table["downstream"])
        table["upstream"] = sorted(set(table["upstream"]))


def build_catalog_manifest(settings: Settings | None = None) -> dict[str, Any]:
    settings = settings or load_settings()
    storage = get_storage(settings)
    updated_at = utc_now()
    bronze = _bronze_tables(storage, updated_at, set())
    silver = _silver_tables(settings, storage, bronze, updated_at, set())
    gold = _gold_tables(settings, storage, updated_at, set())
    all_tables = [*bronze, *silver, *gold]
    shared = _collect_shared_keys(all_tables)
    _apply_join_keys(all_tables, shared)
    _apply_downstream(all_tables)
    gold_names = [table["name"] for table in gold]
    return {
        "catalog_name": CATALOG_NAME,
        "generated_at": updated_at,
        "ontology": {
            "endpoint": "/v1/ontology",
            "artifact": "catalog/ontology.json",
            "entities": ["dim_country", "dim_organization"],
            "relationships": ["bridge_org_signals"],
            "gold_tables": gold_names,
        },
        "datapackage": {
            "endpoint": "/v1/datapackage.json",
            "artifact": "catalog/datapackage.json",
        },
        "schemas": [
            {
                "name": "bronze",
                "description": SCHEMA_DESCRIPTIONS["bronze"],
                "tables": bronze,
            },
            {
                "name": "silver",
                "description": SCHEMA_DESCRIPTIONS["silver"],
                "tables": silver,
            },
            {
                "name": "gold",
                "description": SCHEMA_DESCRIPTIONS["gold"],
                "tables": gold,
            },
        ],
    }


def local_manifest_path(settings: Settings | None = None) -> Path:
    settings = settings or load_settings()
    return settings.warehouse_path.parent / "catalog" / "manifest.json"


def export_catalog(settings: Settings | None = None) -> dict[str, str]:
    settings = settings or load_settings()
    manifest = build_catalog_manifest(settings)
    payload = json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    local_path = local_manifest_path(settings)
    local_path.parent.mkdir(parents=True, exist_ok=True)
    local_path.write_bytes(payload)
    written = {"local": str(local_path)}
    storage = get_storage(settings)
    written["lake"] = storage.write_bytes(MANIFEST_RELATIVE, payload)
    if settings.storage == "s3":
        written["r2"] = written["lake"]
    return written
