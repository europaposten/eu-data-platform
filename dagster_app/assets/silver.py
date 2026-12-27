from dagster import MaterializeResult, asset

from dagster_app.assets.bronze import bronze_payloads
from eu_data_platform.silver.transform import build_silver


@asset(group_name="silver", deps=[bronze_payloads])
def silver_tables() -> MaterializeResult:
    counts = build_silver()
    return MaterializeResult(metadata=counts)
