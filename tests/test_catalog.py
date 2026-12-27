from __future__ import annotations

import json
import math
from datetime import UTC, date, datetime
from pathlib import Path

from eu_data_platform.config import load_settings
from eu_data_platform.export.catalog import (
    SAMPLE_ROW_LIMIT,
    build_catalog_manifest,
    export_catalog,
    json_safe_value,
    local_manifest_path,
)
from eu_data_platform.warehouse import GOLD_TABLES, SILVER_TABLES


def test_json_safe_value_serializes_dates_nan_and_truncates() -> None:
    assert json_safe_value(date(2026, 12, 21)) == "2026-12-21"
    stamp = datetime(2026, 12, 21, 6, 0, tzinfo=UTC)
    assert json_safe_value(stamp) == "2026-12-21T06:00:00Z"
    assert json_safe_value(float("nan")) is None
    assert json_safe_value(float("inf")) is None
    assert json_safe_value(-math.inf) is None
    long_text = "x" * 400
    truncated = json_safe_value(long_text)
    assert isinstance(truncated, str)
    assert len(truncated) <= 240
    json.dumps({"value": truncated})


def test_catalog_manifest_covers_bronze_silver_gold(platform: Path) -> None:
    settings = load_settings()
    written = export_catalog(settings)
    local_path = local_manifest_path(settings)
    lake_path = Path(settings.lake_uri) / "catalog" / "manifest.json"
    assert local_path.exists()
    assert lake_path.exists()
    assert written["local"] == str(local_path)

    manifest = json.loads(local_path.read_text(encoding="utf-8"))
    assert manifest["catalog_name"] == "eu_data_platform"
    assert manifest["generated_at"].endswith("Z")
    schemas = {schema["name"]: schema for schema in manifest["schemas"]}
    assert set(schemas) == {"bronze", "silver", "gold"}

    bronze_names = {table["name"] for table in schemas["bronze"]["tables"]}
    silver_names = {table["name"] for table in schemas["silver"]["tables"]}
    gold_names = {table["name"] for table in schemas["gold"]["tables"]}

    assert "raw_payloads" in bronze_names
    assert "eurostat_prc_hicp_minr" in bronze_names
    assert set(SILVER_TABLES) <= silver_names
    assert "stg_macro_observations" in silver_names
    assert set(GOLD_TABLES) == gold_names

    gold = next(table for table in schemas["gold"]["tables"] if table["name"] == "eu_macro_panel")
    assert gold["full_name"] == "eu_data_platform.gold.eu_macro_panel"
    assert gold["table_type"] == "MANAGED"
    assert gold["format"] == "PARQUET"
    assert gold["api_endpoint"] == "/v1/marts/eu_macro_panel"
    assert gold["row_count"] > 0
    assert gold["column_count"] == len(gold["columns"])
    assert gold["storage_path"].startswith("r2://eu-data-lake/gold/")
    types = {column["name"]: column["type"] for column in gold["columns"]}
    assert types["obs_value"] in {"DOUBLE", "FLOAT"}
    assert types["series_id"] == "VARCHAR"
    assert types["_is_commercial_eligible"] == "BOOLEAN"
    join_keys = {column["name"] for column in gold["columns"] if column["join_key"]}
    assert "geo_iso2" in join_keys or "geo_code" in join_keys
    assert "period" in join_keys
    assert len(gold["sample_rows"]) <= SAMPLE_ROW_LIMIT
    assert gold["sample_rows"]
    assert set(gold["sample_rows"][0]) == {column["name"] for column in gold["columns"]}
    assert gold["upstream"]
    json.dumps(manifest)

    bronze = next(table for table in schemas["bronze"]["tables"] if table["name"] == "raw_payloads")
    assert bronze["table_type"] == "EXTERNAL"
    assert bronze["format"] == "JSON"
    assert bronze["api_endpoint"] is None
    assert len(bronze["sample_rows"]) <= SAMPLE_ROW_LIMIT
    payload = bronze["sample_rows"][0].get("payload_json")
    if isinstance(payload, str):
        assert len(payload) <= 240

    rebuilt = build_catalog_manifest(settings)
    assert {schema["name"] for schema in rebuilt["schemas"]} == {"bronze", "silver", "gold"}
    for schema in rebuilt["schemas"]:
        for table in schema["tables"]:
            assert table["schema"] == schema["name"]
            assert len(table["sample_rows"]) <= SAMPLE_ROW_LIMIT
            for row in table["sample_rows"]:
                json.dumps(row)
