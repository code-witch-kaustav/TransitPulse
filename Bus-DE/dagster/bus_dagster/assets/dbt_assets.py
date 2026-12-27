"""Ordered dbt layer assets: Bronze -> Quarantine -> Silver -> Snapshots -> Gold."""

from dagster import AssetExecutionContext
from dagster_dbt import DbtCliResource, dbt_assets

from bus_dagster.resources.dbt_resource import dbt_project


@dbt_assets(manifest=dbt_project.manifest_path, project=dbt_project, select="path:models/bronze")
def bus_bronze_assets(context: AssetExecutionContext, dbt: DbtCliResource):
    context.log.info("Materializing physical Delta Bronze tables from Raw Volume via read_files().")
    yield from dbt.cli(["build"], context=context).stream()


@dbt_assets(manifest=dbt_project.manifest_path, project=dbt_project, select="path:models/quarantine")
def bus_quarantine_assets(context: AssetExecutionContext, dbt: DbtCliResource):
    context.log.info("Building Quarantine validation tables.")
    yield from dbt.cli(["build"], context=context).stream()


@dbt_assets(manifest=dbt_project.manifest_path, project=dbt_project, select="path:models/silver")
def bus_silver_assets(context: AssetExecutionContext, dbt: DbtCliResource):
    context.log.info("Building incremental Silver models and event-history streams.")
    yield from dbt.cli(["build"], context=context).stream()


@dbt_assets(manifest=dbt_project.manifest_path, project=dbt_project, select="resource_type:snapshot")
def bus_snapshot_assets(context: AssetExecutionContext, dbt: DbtCliResource):
    context.log.info("Running SCD Type 2 dbt snapshots.")
    yield from dbt.cli(["build"], context=context).stream()


@dbt_assets(manifest=dbt_project.manifest_path, project=dbt_project, select="path:models/gold")
def bus_gold_assets(context: AssetExecutionContext, dbt: DbtCliResource):
    context.log.info("Synchronizing surrogate-key registries before Gold build.")
    dbt.cli(["run-operation", "sync_all_surrogate_key_registries"]).wait()
    yield from dbt.cli(["build"], context=context).stream()
