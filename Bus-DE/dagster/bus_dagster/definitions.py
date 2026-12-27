"""Dagster Definitions entry point for the Bus Booking code location."""

from dagster import Definitions

from bus_dagster.assets.dbt_assets import (
    bus_bronze_assets,
    bus_gold_assets,
    bus_quarantine_assets,
    bus_silver_assets,
    bus_snapshot_assets,
)
from bus_dagster.assets.raw_landing_assets import (
    landing_file_source_specs,
    raw_volume_landing_batch,
)
from bus_dagster.assets.source_assets import neon_source_registry
from bus_dagster.checks.pipeline_checks import verify_volume_checkpoints_exist
from bus_dagster.jobs.bus_booking_pipeline import bus_booking_pipeline_job, dbt_reprocess_job
from bus_dagster.resources.databricks_resource import DatabricksResource
from bus_dagster.resources.dbt_resource import build_dbt_resource
from bus_dagster.schedules.daily_schedule import daily_bus_booking_schedule

defs = Definitions(
    assets=[
        neon_source_registry,
        raw_volume_landing_batch,
        *landing_file_source_specs,
        bus_bronze_assets,
        bus_quarantine_assets,
        bus_silver_assets,
        bus_snapshot_assets,
        bus_gold_assets,
    ],
    asset_checks=[verify_volume_checkpoints_exist],
    jobs=[bus_booking_pipeline_job, dbt_reprocess_job],
    schedules=[daily_bus_booking_schedule],
    resources={
        "databricks": DatabricksResource(),
        "dbt": build_dbt_resource(),
    },
)
