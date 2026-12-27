"""dbt Core / dbt-databricks Dagster resource factory."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from dagster_dbt import DbtCliResource, DbtProject

from bus_dagster.config import DBT_PROJECT_DIR, get_env


def _resolve_dbt_executable() -> str:
    bin_dir = Path(sys.executable).parent
    candidate = bin_dir / ("dbt.exe" if sys.platform == "win32" else "dbt")
    if candidate.is_file():
        return str(candidate)
    return shutil.which("dbt") or "dbt"


# Ensure the active virtualenv Scripts/bin directory is on PATH for dagster-dbt's
# internal `prepare_if_dev()` call (which spawns `dbt parse` without inheriting venv PATH).
_venv_bin = str(Path(sys.executable).parent)
if _venv_bin not in os.environ.get("PATH", "").split(os.pathsep):
    os.environ["PATH"] = _venv_bin + os.pathsep + os.environ.get("PATH", "")

dbt_project = DbtProject(
    project_dir=DBT_PROJECT_DIR,
    profiles_dir=DBT_PROJECT_DIR,
    target=get_env("DBT_TARGET", "dev"),
)
dbt_project.prepare_if_dev()


def build_dbt_resource() -> DbtCliResource:
    return DbtCliResource(
        project_dir=dbt_project,
        profiles_dir=DBT_PROJECT_DIR,
        target=get_env("DBT_TARGET", "dev"),
        dbt_executable=_resolve_dbt_executable(),
    )
