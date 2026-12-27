from dagster import MaterializeResult, asset

from dagster_app.assets.silver import silver_tables
from eu_data_platform.config import load_settings
from eu_data_platform.pipeline import publish_gold_exports, run_dbt
from eu_data_platform.warehouse import load_silver, publish_gold


@asset(group_name="gold", deps=[silver_tables])
def gold_marts() -> MaterializeResult:
    settings = load_settings()
    load_silver(settings)
    run_dbt(settings, "build")
    run_dbt(settings, "source freshness")
    publish_gold(settings)
    return MaterializeResult(metadata={"warehouse": str(settings.warehouse_path)})


@asset(group_name="gold", deps=[gold_marts])
def static_exports() -> MaterializeResult:
    published = publish_gold_exports()
    written = published["exports"]
    catalog = published["catalog"]
    ontology = published["ontology"]
    datapackage = published["datapackage"]
    files = len(written) if isinstance(written, dict) else 0
    return MaterializeResult(
        metadata={
            "files": files,
            "catalog": catalog.get("local", "") if isinstance(catalog, dict) else "",
            "ontology": ontology.get("lake", "") if isinstance(ontology, dict) else "",
            "datapackage": datapackage.get("lake", "") if isinstance(datapackage, dict) else "",
        }
    )
