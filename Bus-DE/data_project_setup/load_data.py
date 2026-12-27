"""Validate and idempotently load Bus Booking seed CSVs into bus_booking_db.raw."""

from __future__ import annotations

import argparse
from pathlib import Path

import psycopg

from data_project_setup.common.validation import load_and_validate_seed_dir
from data_project_setup.config import SEED_DATA_DIR
from data_project_setup.neon import get_connection, insert_seed_data


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate CSV headers, types, and foreign-key integrity without connecting to Neon.",
    )
    parser.add_argument(
        "--seed-dir",
        type=Path,
        default=SEED_DATA_DIR,
        help="Directory containing seed CSV files.",
    )
    args = parser.parse_args()

    records, errors = load_and_validate_seed_dir(args.seed_dir)
    if errors:
        print(f"Seed validation failed ({len(errors)} issue(s)):")
        for err in errors[:50]:
            print(f"  - {err}")
        return 1

    print("Seed CSV validation passed:")
    for table, rows in records.items():
        print(f"  - {table}: {len(rows)} rows")

    if args.validate_only:
        return 0

    try:
        with get_connection() as connection:
            with connection.transaction():
                stats_by_table = insert_seed_data(connection, records)
    except (RuntimeError, psycopg.Error, ValueError) as exc:
        print(f"Seed load failed: {exc}")
        return 1

    print("Seed load completed:")
    for table, stats in stats_by_table.items():
        print(
            f"  - {table}: inserted={stats.inserted}, already_existing={stats.already_existing}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
