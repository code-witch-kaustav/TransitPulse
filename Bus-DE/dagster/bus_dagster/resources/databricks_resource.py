"""Trigger and monitor the Databricks Spark JDBC extraction Job (FoodOrder-proven polling).

Strictly waits for a terminal state (`TERMINATED`, `SKIPPED`, `INTERNAL_ERROR`) and
returns ONLY when `result_state == "SUCCESS"` so downstream dbt assets never run
in parallel with or on top of an incomplete/failed extraction.
"""

from __future__ import annotations

import time
from typing import Any

from dagster import ConfigurableResource

from bus_dagster.config import get_env


class DatabricksResource(ConfigurableResource):
    host: str = get_env("DATABRICKS_HOST")
    token: str = get_env("DATABRICKS_TOKEN")
    extraction_job_id: str = get_env("DATABRICKS_EXTRACTION_JOB_ID")
    catalog: str = get_env("DATABRICKS_CATALOG", "bus_booking")
    raw_schema: str = get_env("DATABRICKS_RAW_SCHEMA", "raw")
    raw_volume: str = get_env("DATABRICKS_RAW_VOLUME", "landing_files")
    timeout_minutes: int = 120
    poll_seconds: int = 15

    @staticmethod
    def _enum_value(value: Any) -> str:
        if value is None:
            return "UNKNOWN"
        raw = getattr(value, "value", value)
        return str(raw).upper().split(".")[-1]

    def get_client(self):
        from databricks.sdk import WorkspaceClient

        if not self.host or not self.token:
            raise RuntimeError("DATABRICKS_HOST and DATABRICKS_TOKEN must be configured.")
        return WorkspaceClient(host=self.host, token=self.token)

    def run_extraction_job(self, load_date: str) -> dict[str, Any]:
        """Trigger the Spark JDBC Job and block until terminal SUCCESS."""
        try:
            job_id = int(self.extraction_job_id)
        except (TypeError, ValueError) as exc:
            raise RuntimeError(
                "DATABRICKS_EXTRACTION_JOB_ID must contain the numeric Job ID "
                "for bus_booking_neon_to_volume_extract."
            ) from exc

        client = self.get_client()
        triggered = client.jobs.run_now(
            job_id=job_id,
            notebook_params={
                "load_date": load_date,
                "catalog": self.catalog,
                "schema": self.raw_schema,
                "volume": self.raw_volume,
            },
        )
        run_id = triggered.run_id
        if run_id is None:
            raise RuntimeError(f"Databricks did not return a run_id for Job {job_id}.")

        terminal_states = {"TERMINATED", "SKIPPED", "INTERNAL_ERROR"}
        deadline = time.monotonic() + self.timeout_minutes * 60

        while time.monotonic() < deadline:
            run = client.jobs.get_run(run_id=run_id)
            legacy_state = getattr(run, "state", None)
            current_status = getattr(run, "status", None)

            lifecycle = (
                getattr(legacy_state, "life_cycle_state", None)
                or getattr(current_status, "state", None)
            )
            termination = getattr(current_status, "termination_details", None)
            result = (
                getattr(legacy_state, "result_state", None)
                or getattr(termination, "code", None)
            )

            lifecycle_text = self._enum_value(lifecycle)
            result_text = self._enum_value(result)

            if lifecycle_text in terminal_states:
                if result_text == "SUCCESS":
                    return {
                        "job_id": job_id,
                        "run_id": run_id,
                        "life_cycle_state": lifecycle_text,
                        "result_state": result_text,
                        "load_date": load_date,
                        "ingestion_ready": True,
                    }
                raise RuntimeError(
                    "Databricks extraction Job did not succeed: "
                    f"job_id={job_id}, run_id={run_id}, "
                    f"life_cycle_state={lifecycle_text}, result_state={result_text}."
                )

            time.sleep(max(1, self.poll_seconds))

        raise TimeoutError(
            f"Timed out waiting for Databricks Job {job_id}, run {run_id}, "
            f"after {self.timeout_minutes} minutes."
        )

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
