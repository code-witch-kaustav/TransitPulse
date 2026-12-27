"""Apply numbered DDL files transactionally to bus_booking_db.raw."""

from __future__ import annotations

import argparse
import re
from pathlib import Path
from typing import LiteralString, cast

import psycopg
from psycopg import sql

from data_project_setup.common.schemas import ALL_RAW_TABLES
from data_project_setup.config import DDL_DIR
from data_project_setup.neon import assert_target_database, get_connection

NUMBERED_SQL = re.compile(r"^(\d+)_.*\.sql$", re.IGNORECASE)
EXPECTED_DDL = (
    "01_create_raw_schema.sql",
    "02_create_source_tables.sql",
    "03_create_constraints.sql",
    "04_create_indexes.sql",
)


def discover_ddl_files(directory: Path = DDL_DIR) -> list[Path]:
    def sort_key(path: Path) -> tuple[int, str]:
        match = NUMBERED_SQL.fullmatch(path.name)
        if match is None:
            raise ValueError(f"Not a numbered DDL file: {path.name}")
        return int(match.group(1)), path.name

    files = [p for p in directory.glob("*.sql") if NUMBERED_SQL.fullmatch(p.name)]
    files.sort(key=sort_key)
    missing = [name for name in EXPECTED_DDL if not (directory / name).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing required DDL files: {', '.join(missing)}")
    return files


def _preflight_outside_raw(connection: psycopg.Connection) -> None:
    rows = connection.execute(
        """
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_schema NOT IN ('raw', 'information_schema')
          AND table_schema NOT LIKE 'pg_%%'
          AND table_name = ANY(%s)
        ORDER BY table_schema, table_name
        """,
        (list(ALL_RAW_TABLES),),
    ).fetchall()
    if rows:
        found = ", ".join(f"{r[0]}.{r[1]}" for r in rows)
        raise RuntimeError(f"Conflicting tables exist outside raw schema: {found}")


def apply_ddl(connection: psycopg.Connection, directory: Path = DDL_DIR) -> list[str]:
    files = discover_ddl_files(directory)
    executed: list[str] = []
    with connection.transaction():
        assert_target_database(connection)
        _preflight_outside_raw(connection)
        for path in files:
            statement = path.read_text(encoding="utf-8")
            with connection.cursor() as cur:
                cur.execute(cast(LiteralString, statement))
            executed.append(path.name)
    return executed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        with get_connection() as connection:
            executed = apply_ddl(connection)
    except (FileNotFoundError, RuntimeError, psycopg.Error) as exc:
        print(f"DDL setup failed: {exc}")
        return 1
    print("DDL applied successfully:")
    for name in executed:
        print(f"  - {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
