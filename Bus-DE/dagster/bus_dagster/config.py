"""Dagster environment configuration for Bus Booking Platform."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

DAGSTER_ROOT = Path(__file__).resolve().parents[1]
BUS_DE_ROOT = DAGSTER_ROOT.parent
PROJECT_ROOT = BUS_DE_ROOT.parent
DBT_PROJECT_DIR = BUS_DE_ROOT / "dbt_bus"
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)


def get_env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()
