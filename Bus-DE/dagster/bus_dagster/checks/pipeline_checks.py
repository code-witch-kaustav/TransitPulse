"""Asset checks validating extraction completion and checkpoint progress."""

from dagster import AssetCheckResult, asset_check

from bus_dagster.resources.databricks_resource import DatabricksResource


@asset_check(asset="raw_volume_landing_batch", description="Verify Databricks Spark JDBC checkpoints exist for both mutable and event-history groups.")
def verify_volume_checkpoints_exist(databricks: DatabricksResource) -> AssetCheckResult:
    checkpoints = databricks.list_volume_checkpoints()
    state_count = len(checkpoints.get("current_state", []))
    event_count = len(checkpoints.get("event_history", []))
    passed = state_count > 0 and event_count > 0
    return AssetCheckResult(
        passed=passed,
        metadata={
            "current_state_checkpoints": state_count,
            "event_history_checkpoints": event_count,
        },
    )
