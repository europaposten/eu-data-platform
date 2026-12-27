"""End-to-end phase 1 pipeline with a dbt circuit breaker before publication."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from eu_data_platform.config import Settings, load_settings
from eu_data_platform.export.catalog import export_catalog
from eu_data_platform.export.datapackage import export_datapackage
from eu_data_platform.export.ontology import export_ontology
from eu_data_platform.export.static import export_static
from eu_data_platform.ingest.bronze import ingest_all
from eu_data_platform.silver.transform import build_silver
from eu_data_platform.warehouse import load_silver, publish_gold


class CircuitBreakerError(RuntimeError):
    pass


def run_dbt(settings: Settings, command: str | list[str] = "build") -> None:
    project = settings.repo_root / "dbt_project"
    env = os.environ.copy()
    env["EU_DATA_WAREHOUSE"] = str(settings.warehouse_path)
    env["DBT_PROFILES_DIR"] = str(project)
    args = command.split() if isinstance(command, str) else command
    result = subprocess.run(
        ["dbt", *args, "--project-dir", str(project), "--profiles-dir", str(project)],
        cwd=settings.repo_root,
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise CircuitBreakerError(
            "dbt circuit breaker tripped; Gold was not published.\n"
            + result.stdout[-4000:]
            + "\n"
            + result.stderr[-2000:]
        )


def publish_gold_exports(settings: Settings | None = None) -> dict[str, object]:
    """Write static Gold files plus catalog, ontology and datapackage artifacts."""
    settings = settings or load_settings()
    return {
        "exports": export_static(settings),
        "catalog": export_catalog(settings),
        "ontology": export_ontology(settings),
        "datapackage": export_datapackage(settings),
    }


def run_pipeline(settings: Settings | None = None, *, publish: bool = True) -> dict[str, object]:
    settings = settings or load_settings()
    bronze = ingest_all(settings)
    ingest_status = getattr(ingest_all, "last_status", {})
    silver = build_silver(settings, bronze_records=bronze)
    load_silver(settings)
    run_dbt(settings, "build")
    run_dbt(settings, "source freshness")
    if publish:
        publish_gold(settings)
        published = publish_gold_exports(settings)
        exports = published["exports"]
        catalog = published["catalog"]
        ontology = published["ontology"]
        datapackage = published["datapackage"]
    else:
        exports = {}
        catalog = export_catalog(settings)
        ontology = export_ontology(settings)
        datapackage = export_datapackage(settings)
    return {
        "bronze_payloads": len(bronze),
        "silver": silver,
        "exports": exports,
        "catalog": catalog,
        "ontology": ontology,
        "datapackage": datapackage,
        "warehouse": str(settings.warehouse_path),
        "ingest_status": ingest_status,
    }


def dbt_test(settings: Settings | None = None) -> None:
    run_dbt(settings or load_settings(), "test")


def project_root() -> Path:
    return load_settings().repo_root
