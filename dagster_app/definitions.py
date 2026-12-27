"""Dagster definitions for the phase 1 lakehouse."""

from __future__ import annotations

from dagster import Definitions, ScheduleDefinition, define_asset_job

from dagster_app.assets.bronze import bronze_payloads
from dagster_app.assets.gold import gold_marts, static_exports
from dagster_app.assets.silver import silver_tables

daily_pipeline = define_asset_job(
    name="daily_pipeline",
    selection=[bronze_payloads, silver_tables, gold_marts, static_exports],
)

defs = Definitions(
    assets=[bronze_payloads, silver_tables, gold_marts, static_exports],
    jobs=[daily_pipeline],
    schedules=[
        ScheduleDefinition(
            job=daily_pipeline,
            cron_schedule="0 6 * * *",
            execution_timezone="Europe/Copenhagen",
        )
    ],
)
