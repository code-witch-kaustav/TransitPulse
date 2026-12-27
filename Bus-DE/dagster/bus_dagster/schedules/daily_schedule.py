"""Conservative daily schedule tailored for Databricks Free Edition quotas."""

from dagster import DefaultScheduleStatus, ScheduleDefinition

from bus_dagster.jobs.bus_booking_pipeline import bus_booking_pipeline_job

daily_bus_booking_schedule = ScheduleDefinition(
    job=bus_booking_pipeline_job,
    cron_schedule="0 2 * * *",
    execution_timezone="Asia/Kolkata",
    default_status=DefaultScheduleStatus.STOPPED,
    description="Daily 02:00 IST run (enable only after verifying manual end-to-end run).",
)
