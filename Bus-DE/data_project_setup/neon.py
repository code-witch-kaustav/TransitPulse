"""Shared Psycopg 3 operations for Bus Booking Platform Neon database."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import psycopg
from psycopg import sql

from data_project_setup.common.schemas import SEED_LOAD_ORDER, TABLE_SCHEMAS
from data_project_setup.config import TARGET_DATABASE_NAME, TARGET_SCHEMA, get_database_url


@dataclass
class LoadStats:
    inserted: int = 0
    already_existing: int = 0


def assert_target_database(connection: psycopg.Connection) -> None:
    row = connection.execute("SELECT current_database() AS name").fetchone()
    actual_name = row[0] if row is not None else None
    if actual_name != TARGET_DATABASE_NAME:
        raise RuntimeError(
            f"Connected database is {actual_name!r}; expected "
            f"{TARGET_DATABASE_NAME!r}. No operation was performed."
        )


def get_connection() -> psycopg.Connection:
    """Open a Psycopg 3 connection guarded by target-database verification."""
    connection = psycopg.connect(get_database_url())
    try:
        assert_target_database(connection)
    except (RuntimeError, psycopg.Error):
        connection.close()
        raise
    return connection


def insert_seed_data(
    connection: psycopg.Connection,
    records: dict[str, list[dict[str, Any]]],
) -> dict[str, LoadStats]:
    """Idempotently insert seed rows without modifying existing records."""
    assert_target_database(connection)
    unsupported = set(records) - set(TABLE_SCHEMAS)
    if unsupported:
        raise ValueError(f"Unsupported seed tables: {', '.join(sorted(unsupported))}")

    results: dict[str, LoadStats] = {}
    for table in SEED_LOAD_ORDER:
        if table not in records:
            continue
        schema = TABLE_SCHEMAS[table]
        columns = [c.name for c in schema.columns]
        query = sql.SQL(
            "INSERT INTO {}.{} ({}) VALUES ({}) ON CONFLICT ({}) DO NOTHING"
        ).format(
            sql.Identifier(TARGET_SCHEMA),
            sql.Identifier(table),
            sql.SQL(", ").join(sql.Identifier(c) for c in columns),
            sql.SQL(", ").join(sql.Placeholder() for _ in columns),
            sql.Identifier(schema.primary_key),
        )
        stats = LoadStats()
        with connection.cursor() as cur:
            for rec in records[table]:
                cur.execute(query, [rec[c] for c in columns])
                if cur.rowcount == 1:
                    stats.inserted += 1
                else:
                    stats.already_existing += 1
        results[table] = stats
    return results
