"""Centralized paths and environment configuration for Bus Booking Neon tasks."""

import os
from pathlib import Path

from dotenv import load_dotenv

PACKAGE_DIR = Path(__file__).resolve().parent
BUS_DE_ROOT = PACKAGE_DIR.parent
PROJECT_ROOT = BUS_DE_ROOT.parent
DDL_DIR = PACKAGE_DIR / "ddl"
DATASET_DIR = PACKAGE_DIR / "datasets"
SEED_DATA_DIR = DATASET_DIR / "seed"
CHANGE_BATCH_DIR = DATASET_DIR / "change_batches"
ENV_FILE = PROJECT_ROOT / ".env"
TARGET_DATABASE_NAME = "bus_booking_db"
TARGET_SCHEMA = "raw"

load_dotenv(ENV_FILE)


def get_database_url() -> str:
    """Return the configured Neon URL without logging or exposing its value."""
    database_url = (
        os.environ.get("NEON_DATABASE_URL", "").strip()
        or os.environ.get("DATABASE_URL", "").strip()
    )
    if not database_url:
        raise RuntimeError(
            f"NEON_DATABASE_URL (or DATABASE_URL) is not set. Configure it in {ENV_FILE} or the environment."
        )
    return database_url
