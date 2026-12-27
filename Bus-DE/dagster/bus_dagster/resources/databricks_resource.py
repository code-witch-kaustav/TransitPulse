"""Databricks SDK resource triggering the Spark JDBC extraction notebook job."""

from __future__ import annotations

from dagster import ConfigurableResource
from databricks.sdk import WorkspaceClient

from bus_dagster.config import get_env


class DatabricksResource(ConfigurableResource):
    host: str = get_env("DATABRICKS_HOST")
    token: str = get_env("DATABRICKS_TOKEN")
    extraction_job_id: str = get_env("DATABRICKS_EXTRACTION_JOB_ID")
    catalog: str = get_env("DATABRICKS_CATALOG", "bus_booking")
    raw_schema: str = get_env("DATABRICKS_RAW_SCHEMA", "raw")
    raw_volume: str = get_env("DATABRICKS_RAW_VOLUME", "landing_files")

    def get_client(self) -> WorkspaceClient:
        if not self.host or not self.token:
            raise RuntimeError("DATABRICKS_HOST and DATABRICKS_TOKEN must be configured.")
        return WorkspaceClient(host=self.host, token=self.token)

    def run_extraction_job(self, load_date: str) -> dict[str, object]:
        if not self.extraction_job_id:
            raise RuntimeError("DATABRICKS_EXTRACTION_JOB_ID is not configured.")
        client = self.get_client()
        waiter = client.jobs.run_now(
            job_id=int(self.extraction_job_id),
            notebook_params={
                "load_date": load_date,
                "catalog": self.catalog,
                "schema": self.raw_schema,
                "volume": self.raw_volume,
            },
        )
        completed = waiter.result()
        return {
            "run_id": completed.run_id,
            "state": str(completed.state.result_state) if completed.state else "UNKNOWN",
            "load_date": load_date,
        }

    def list_volume_checkpoints(self) -> dict[str, list[str]]:
        client = self.get_client()
        root = f"/Volumes/{self.catalog}/{self.raw_schema}/{self.raw_volume}/_checkpoints"
        out: dict[str, list[str]] = {}
        for group in ("current_state", "event_history"):
            try:
                entries = list(client.files.list_directory_contents(f"{root}/{group}"))
                out[group] = [e.name for e in entries if e.name]
            except Exception:
                out[group] = []
        return out
