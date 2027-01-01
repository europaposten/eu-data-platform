"""Load Silver Delta tables into DuckDB and publish Gold tables back to Delta."""

from __future__ import annotations

from pathlib import Path

import duckdb

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.storage.backend import LakeStorage, get_storage

SILVER_TABLES = (
    "macro_observations",
    "parliament_meps",
    "parliament_votes",
    "parliament_member_votes",
    "energy_observations",
    "ted_notices",
    "lobby_organisations",
    "sanctions_entities",
)

GOLD_TABLES = (
    "eu_macro_panel",
    "eu_parliament_votes",
    "eu_energy_flows",
    "ted_dk_eu_tenders",
    "ted_procurement_summary",
    "eu_lobby_register_summary",
    "eu_sanctions_summary",
    "eu_tobacco_measures",
    "eu_indonesia_agreements",
    "eu_indonesia_tariff_lines",
    "news_signals",
    "dim_country",
    "dim_organization",
    "bridge_org_signals",
)


def _sql_literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _configure_r2(con: duckdb.DuckDBPyConnection, settings: Settings) -> None:
    if settings.storage != "s3":
        return
    endpoint = (settings.r2_endpoint or "").replace("https://", "").replace("http://", "")
    if not endpoint or not settings.r2_access_key_id or not settings.r2_secret_access_key:
        raise RuntimeError("S3/R2 warehouse reads require R2_ENDPOINT and access keys")
    con.execute("INSTALL httpfs")
    con.execute("LOAD httpfs")
    con.execute(f"SET s3_region={_sql_literal(settings.aws_region or 'auto')}")
    con.execute(f"SET s3_endpoint={_sql_literal(endpoint)}")
    con.execute(f"SET s3_access_key_id={_sql_literal(settings.r2_access_key_id)}")
    con.execute(f"SET s3_secret_access_key={_sql_literal(settings.r2_secret_access_key)}")
    con.execute("SET s3_url_style='path'")
    con.execute("SET s3_use_ssl=true")


def connect(settings: Settings | None = None) -> duckdb.DuckDBPyConnection:
    settings = settings or load_settings()
    settings.warehouse_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(settings.warehouse_path))
    _configure_r2(con, settings)
    return con


def load_silver(settings: Settings | None = None, storage: LakeStorage | None = None) -> None:
    settings = settings or load_settings()
    storage = storage or get_storage(settings)
    con = connect(settings)
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS silver")
        for name in SILVER_TABLES:
            frame = storage.read_delta(f"silver/{name}").to_pandas()
            con.register(f"_{name}", frame)
            con.execute(f"CREATE OR REPLACE TABLE silver.{name} AS SELECT * FROM _{name}")
            con.unregister(f"_{name}")
    finally:
        con.close()


def publish_gold(settings: Settings | None = None, storage: LakeStorage | None = None) -> None:
    settings = settings or load_settings()
    storage = storage or get_storage(settings)
    con = connect(settings)
    try:
        for name in GOLD_TABLES:
            frame = con.execute(f"SELECT * FROM gold.{name}").fetch_df()
            storage.write_delta(f"gold/{name}", _arrow(frame))
    finally:
        con.close()


def _arrow(frame):
    import pyarrow as pa

    return pa.Table.from_pandas(frame, preserve_index=False)


def _gold_table_in_duckdb(name: str, settings: Settings) -> bool:
    if not Path(settings.warehouse_path).exists():
        return False
    con = connect(settings)
    try:
        rows = con.execute(
            """
            SELECT 1
            FROM information_schema.tables
            WHERE table_schema = 'gold' AND table_name = ?
            """,
            [name],
        ).fetchall()
        return bool(rows)
    except Exception:
        return False
    finally:
        con.close()


def gold_frame(name: str, settings: Settings | None = None):
    settings = settings or load_settings()
    if _gold_table_in_duckdb(name, settings):
        con = connect(settings)
        try:
            return con.execute(f"SELECT * FROM gold.{name}").fetch_df()
        finally:
            con.close()
    storage = get_storage(settings)
    if storage.delta_exists(f"gold/{name}"):
        return storage.read_delta(f"gold/{name}").to_pandas()
    raise FileNotFoundError(f"Gold mart {name} is not available in DuckDB or the lake")


def warehouse_ready(settings: Settings | None = None) -> bool:
    settings = settings or load_settings()
    if Path(settings.warehouse_path).exists():
        return True
    storage = get_storage(settings)
    return any(storage.delta_exists(f"gold/{name}") for name in GOLD_TABLES)
