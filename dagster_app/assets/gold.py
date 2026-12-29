from dagster import MaterializeResult, asset

from dagster_app.assets.silver import silver_tables
from eu_data_platform.config import load_settings
from eu_data_platform.pipeline import (
    CircuitBreakerError,
    check_freshness,
    publish_gold_exports,
    raise_for_source_problems,
    read_source_status,
    run_dbt,
)
from eu_data_platform.warehouse import load_silver, publish_gold


@asset(group_name="gold", deps=[silver_tables])
def gold_marts() -> MaterializeResult:
    settings = load_settings()
    load_silver(settings)
    run_dbt(settings, "build")
    try:
        check_freshness(settings)
    except CircuitBreakerError as exc:
        # Reported after the static exports are written, so Gold is still published.
        print(f"WARNING: {exc}")
    # Publish Gold even when one upstream source is degraded, so the other marts stay current.
    publish_gold(settings)
    source_status = read_source_status(settings)
    degraded = source_status.get("degraded_sources", [])
    return MaterializeResult(
        metadata={
            "warehouse": str(settings.warehouse_path),
            "source_health": source_status.get("overall", "unknown"),
            "degraded_sources": ", ".join(degraded) if degraded else "none",
        }
    )


@asset(group_name="gold", deps=[gold_marts])
def static_exports() -> MaterializeResult:
    published = publish_gold_exports()
    written = published["exports"]
    catalog = published["catalog"]
    ontology = published["ontology"]
    datapackage = published["datapackage"]
    files = len(written) if isinstance(written, dict) else 0
    # Fail the workflow only now, after Gold and the static exports are published.
    raise_for_source_problems(load_settings())
    return MaterializeResult(
        metadata={
            "files": files,
            "catalog": catalog.get("local", "") if isinstance(catalog, dict) else "",
            "ontology": ontology.get("lake", "") if isinstance(ontology, dict) else "",
            "datapackage": datapackage.get("lake", "") if isinstance(datapackage, dict) else "",
        }
    )
