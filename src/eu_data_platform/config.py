"""Environment-driven settings. Storage backend changes without code edits."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


def find_repo_root() -> Path:
    env_root = os.environ.get("EU_DATA_ROOT")
    if env_root:
        return Path(env_root).resolve()
    cwd = Path.cwd()
    if (cwd / "contracts" / "source_registry.yml").exists():
        return cwd
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "contracts" / "source_registry.yml").exists():
            return parent
    return cwd


@dataclass(frozen=True)
class Settings:
    mode: str
    storage: str
    repo_root: Path
    lake_uri: str
    warehouse_path: Path
    export_dir: Path
    api_db_path: Path
    fixture_dir: Path
    registry_path: Path
    r2_endpoint: str | None
    r2_access_key_id: str | None
    r2_secret_access_key: str | None
    r2_bucket: str | None
    aws_region: str
    bootstrap_api_key: str | None
    bootstrap_tenant: str
    rate_limit_per_minute: int | None
    api_key_registry: str
    api_keys_file: Path | None
    api_keys_json: str | None
    sharing_endpoint: str
    sharing_token: str | None

    @property
    def is_live(self) -> bool:
        return self.mode == "live"


def load_settings() -> Settings:
    load_dotenv()
    root = find_repo_root()
    lake = os.environ.get("EU_DATA_LAKE_URI", str(root / "data" / "lake"))
    default_warehouse = str(root / "data" / "warehouse" / "eu_data.duckdb")
    warehouse = Path(os.environ.get("EU_DATA_WAREHOUSE", default_warehouse))
    if not warehouse.is_absolute():
        warehouse = (root / warehouse).resolve()
    export_dir = Path(os.environ.get("EU_DATA_EXPORT_DIR", str(root / "data" / "export")))
    if not export_dir.is_absolute():
        export_dir = (root / export_dir).resolve()
    api_db = Path(os.environ.get("EU_DATA_API_DB", str(root / "data" / "api" / "tenants.sqlite")))
    if not api_db.is_absolute():
        api_db = (root / api_db).resolve()
    keys_file_raw = os.environ.get("EU_DATA_API_KEYS_FILE", "").strip()
    keys_file = Path(keys_file_raw) if keys_file_raw else None
    if keys_file is not None and not keys_file.is_absolute():
        keys_file = (root / keys_file).resolve()
    rate_limit_raw = os.environ.get("RATE_LIMIT_PER_MINUTE")
    return Settings(
        mode=os.environ.get("EU_DATA_MODE", "fixture").strip().lower(),
        storage=os.environ.get("EU_DATA_STORAGE", "local").strip().lower(),
        repo_root=root,
        lake_uri=lake,
        warehouse_path=warehouse,
        export_dir=export_dir,
        api_db_path=api_db,
        fixture_dir=root / "tests" / "fixtures",
        registry_path=root / "contracts" / "source_registry.yml",
        r2_endpoint=os.environ.get("R2_ENDPOINT"),
        r2_access_key_id=os.environ.get("R2_ACCESS_KEY_ID"),
        r2_secret_access_key=os.environ.get("R2_SECRET_ACCESS_KEY"),
        r2_bucket=os.environ.get("R2_BUCKET"),
        aws_region=os.environ.get("AWS_REGION", "auto"),
        bootstrap_api_key=os.environ.get("API_BOOTSTRAP_KEY"),
        bootstrap_tenant=os.environ.get("API_BOOTSTRAP_TENANT", "europaposten"),
        rate_limit_per_minute=int(rate_limit_raw) if rate_limit_raw else None,
        api_key_registry=os.environ.get("EU_DATA_KEY_REGISTRY", "sqlite").strip().lower(),
        api_keys_file=keys_file,
        api_keys_json=os.environ.get("EU_DATA_API_KEYS_JSON"),
        sharing_endpoint=os.environ.get(
            "EU_DATA_SHARING_ENDPOINT", "https://sharing.example.dk/delta-sharing"
        ),
        sharing_token=os.environ.get("EU_DATA_SHARING_TOKEN"),
    )
