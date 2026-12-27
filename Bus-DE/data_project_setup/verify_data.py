"""Verify bus_booking_db.raw tables, row counts, constraints, and event-history invariants."""

from __future__ import annotations

import argparse

import psycopg
from psycopg import sql

from data_project_setup.common.schemas import (
    ALL_RAW_TABLES,
    EVENT_HISTORY_TABLES,
    SEED_LOAD_ORDER,
)
from data_project_setup.config import TARGET_SCHEMA
from data_project_setup.neon import assert_target_database, get_connection


def run_verification(connection: psycopg.Connection) -> list[str]:
    assert_target_database(connection)
    failures: list[str] = []

    existing = {
        r[0]
        for r in connection.execute(
            """
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = %s
            """,
            (TARGET_SCHEMA,),
        ).fetchall()
    }
    missing = [t for t in ALL_RAW_TABLES if t not in existing]
    if missing:
        failures.append(f"Missing tables in {TARGET_SCHEMA}: {', '.join(missing)}")
        return failures

    print("Row counts in raw schema:")
    for table in SEED_LOAD_ORDER:
        cnt = connection.execute(
            sql.SQL("SELECT COUNT(*) FROM {}.{}").format(
                sql.Identifier(TARGET_SCHEMA), sql.Identifier(table)
            )
        ).fetchone()[0]
        print(f"  - raw.{table}: {cnt}")
        if cnt == 0:
            failures.append(f"Seed table raw.{table} is empty")

    # Verify partial unique index for active seat ownership
    idx_row = connection.execute(
        """
        SELECT indexname FROM pg_indexes
        WHERE schemaname = 'raw'
          AND tablename = 'booking_seats'
          AND indexname = 'uq_booking_seats_active_trip_seat'
        """
    ).fetchone()
    if idx_row is None:
        failures.append("Missing partial unique index uq_booking_seats_active_trip_seat")

    # Verify event ingestion counters seeded for all 6 streams
    counter_streams = {
        r[0]
        for r in connection.execute(
            "SELECT stream_name FROM raw.event_ingestion_counters"
        ).fetchall()
    }
    missing_streams = [t for t in EVENT_HISTORY_TABLES if t not in counter_streams]
    if missing_streams:
        failures.append(f"Missing ingestion counter rows: {', '.join(missing_streams)}")

    # Verify immutability + seq triggers exist on every event-history table
    triggers = {
        (r[0], r[1])
        for r in connection.execute(
            """
            SELECT event_object_table, trigger_name
            FROM information_schema.triggers
            WHERE event_object_schema = 'raw'
            """
        ).fetchall()
    }
    for t in EVENT_HISTORY_TABLES:
        if (t, f"trg_{t}_immutable") not in triggers:
            failures.append(f"Missing immutability trigger on raw.{t}")
        if (t, f"trg_{t}_seq") not in triggers:
            failures.append(f"Missing ingestion_seq trigger on raw.{t}")

    # Verify trip_seats inventory matches bus total_seats for every trip
    mismatched_trips = connection.execute(
        """
        SELECT t.trip_id, b.total_seats, COUNT(ts.trip_seat_id) AS actual_seats
        FROM raw.trips t
        JOIN raw.buses b ON b.bus_id = t.bus_id
        LEFT JOIN raw.trip_seats ts ON ts.trip_id = t.trip_id
        GROUP BY t.trip_id, b.total_seats
        HAVING COUNT(ts.trip_seat_id) <> b.total_seats
        """
    ).fetchall()
    if mismatched_trips:
        failures.append(f"Trip seat count mismatches: {mismatched_trips[:5]}")

    # Verify provisional refund policy tiers exist
    policy_cnt = connection.execute(
        "SELECT COUNT(*) FROM raw.refund_policies WHERE is_active = TRUE"
    ).fetchone()[0]
    if policy_cnt == 0:
        failures.append("No active refund policies found in raw.refund_policies")

    return failures


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        with get_connection() as connection:
            failures = run_verification(connection)
    except (RuntimeError, psycopg.Error) as exc:
        print(f"Verification failed to execute: {exc}")
        return 1

    if failures:
        print("Verification FAILED:")
        for item in failures:
            print(f"  - {item}")
        return 1

    print("All Neon schema, seed, constraint, and trigger checks PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
