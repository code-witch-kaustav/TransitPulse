"""Coordinates Databricks Spark JDBC incremental extraction into Unity Catalog Raw Volume."""

from datetime import date

from dagster import AssetExecutionContext, AssetKey, AssetSpec, MetadataValue, Output, asset

from bus_dagster.resources.databricks_resource import DatabricksResource

LANDING_FILE_ENTITIES: tuple[str, ...] = (
    "cities", "stops", "operators", "routes", "buses", "trips", "trip_seats",
    "users", "passengers", "bookings", "booking_passengers", "booking_seats",
    "payment_transactions", "payment_attempts", "refund_requests", "refund_transactions",
    "booking_event_history", "passenger_event_history", "seat_allocation_history",
    "payment_event_history", "refund_event_history", "trip_event_history",
)

# Connects `raw_volume_landing_batch` -> each unique dbt `landing_files/*` source asset (FoodOrder pattern).
landing_file_source_specs: list[AssetSpec] = [
    AssetSpec(
        key=AssetKey(["landing_files", entity]),
        deps=[AssetKey(["raw_volume_landing_batch"])],
        group_name="bus_booking_ingestion",
        description=f"Logical Volume CSV landing folder `/Volumes/bus_booking/raw/landing_files/{entity}/*/*.csv`.",
    )
    for entity in LANDING_FILE_ENTITIES
]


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
            "life_cycle_state": str(result.get("life_cycle_state")),
            "result_state": str(result.get("result_state")),
            "checkpoints": MetadataValue.json(checkpoints),
        },
    )
