"""Dagster job definitions."""

from dagster import AssetSelection, define_asset_job

bus_booking_pipeline_job = define_asset_job(
    name="bus_booking_pipeline_job",
    selection=AssetSelection.all(),
    description="Full end-to-end orchestration: Spark JDBC landing -> dbt Bronze/Quarantine/Silver/Snapshots/Gold.",
)

dbt_reprocess_job = define_asset_job(
    name="dbt_reprocess_job",
    selection=AssetSelection.groups("bus_booking_dbt"),
    description="Rebuilds dbt layers over CSV batches already landed in the Raw Volume.",
)
