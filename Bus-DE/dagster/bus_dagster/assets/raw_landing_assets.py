"""Coordinates Databricks Spark JDBC incremental extraction into Unity Catalog Raw Volume."""

from datetime import date

from dagster import AssetExecutionContext, MetadataValue, Output, asset

from bus_dagster.resources.databricks_resource import DatabricksResource


@asset(
    group_name="bus_booking_ingestion",
    deps=["neon_source_registry"],
    description="Triggers and monitors the Databricks Spark JDBC notebook job writing date-wise CSVs into raw.landing_files.",
)
def raw_volume_landing_batch(
    context: AssetExecutionContext,
    databricks: DatabricksResource,
) -> Output[dict[str, object]]:
    load_date = date.today().isoformat()
    result = databricks.run_extraction_job(load_date=load_date)
    checkpoints = databricks.list_volume_checkpoints()
    context.log.info(f"Databricks JDBC extraction finished: {result}")
    return Output(
        value={**result, "checkpoints": checkpoints},
        metadata={
            "load_date": load_date,
            "databricks_run_id": str(result.get("run_id")),
            "result_state": str(result.get("state")),
            "checkpoints": MetadataValue.json(checkpoints),
        },
    )
