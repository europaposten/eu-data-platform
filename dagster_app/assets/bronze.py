from dagster import MaterializeResult, MetadataValue, asset

from eu_data_platform.ingest.bronze import ingest_all


@asset(group_name="bronze")
def bronze_payloads() -> MaterializeResult:
    records = ingest_all()
    status = getattr(ingest_all, "last_status", {})
    return MaterializeResult(
        metadata={
            "payloads": len(records),
            "ingest_status": MetadataValue.json(status),
        }
    )
