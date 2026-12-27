from __future__ import annotations

import os
from pathlib import Path

import pytest

from eu_data_platform.pipeline import run_pipeline


@pytest.fixture(scope="session")
def platform(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = Path(__file__).resolve().parents[1]
    lake = tmp_path_factory.mktemp("lake")
    warehouse = tmp_path_factory.mktemp("warehouse") / "eu_data.duckdb"
    export_dir = tmp_path_factory.mktemp("export")
    api_db = tmp_path_factory.mktemp("api") / "tenants.sqlite"
    os.environ["EU_DATA_ROOT"] = str(root)
    os.environ["EU_DATA_MODE"] = "fixture"
    os.environ["EU_DATA_STORAGE"] = "local"
    os.environ["EU_DATA_LAKE_URI"] = str(lake)
    os.environ["EU_DATA_WAREHOUSE"] = str(warehouse)
    os.environ["EU_DATA_EXPORT_DIR"] = str(export_dir)
    os.environ["EU_DATA_API_DB"] = str(api_db)
    os.environ["API_BOOTSTRAP_KEY"] = "test-key"
    os.environ["API_BOOTSTRAP_TENANT"] = "europaposten"
    os.environ["RATE_LIMIT_PER_MINUTE"] = "60"
    os.environ["DBT_TARGET"] = "dev"
    run_pipeline()
    return root
