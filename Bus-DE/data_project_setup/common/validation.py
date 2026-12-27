"""CSV parsing and referential-integrity validation for Bus Booking seed datasets."""

from __future__ import annotations

import csv
import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from uuid import UUID

from data_project_setup.common.schemas import (
    SEED_LOAD_ORDER,
    TABLE_SCHEMAS,
    ColumnSpec,
)

VALID_STOP_TYPES = {"BOARDING", "DROPPING", "BOTH"}
VALID_LAYOUTS = {"SEATER_2X2", "SEATER_2X1", "SLEEPER_DUAL_DECK", "SEMI_SLEEPER_DUAL_DECK"}
VALID_TRIP_STATUSES = {"SCHEDULED", "BOARDING", "DEPARTED", "COMPLETED", "CANCELLED"}
VALID_SEAT_STATUSES = {"AVAILABLE", "HELD", "BOOKED", "BLOCKED"}
VALID_DECKS = {"LOWER", "UPPER"}
VALID_SEAT_TYPES = {"SEATER", "SLEEPER", "SEMI_SLEEPER"}


def _parse_bool(raw: str, col: str) -> bool:
    norm = raw.strip().lower()
    if norm in {"true", "1", "yes"}:
        return True
    if norm in {"false", "0", "no"}:
        return False
    raise ValueError(f"Invalid boolean for {col}: {raw!r}")


def parse_value(raw: str | None, spec: ColumnSpec) -> Any:
    if raw is None or raw.strip() == "":
        if spec.nullable:
            return None
        raise ValueError(f"Missing required value for column {spec.name}")

    val = raw.strip()
    if spec.kind in {"text", "char3"}:
        if spec.kind == "char3" and len(val) != 3:
            raise ValueError(f"{spec.name} must be 3-char ISO currency code, got {val!r}")
        return val
    if spec.kind == "uuid":
        return UUID(val)
    if spec.kind in {"smallint", "integer", "bigint"}:
        return int(val)
    if spec.kind == "numeric":
        try:
            return Decimal(val)
        except InvalidOperation as exc:
            raise ValueError(f"Invalid decimal for {spec.name}: {val!r}") from exc
    if spec.kind == "boolean":
        return _parse_bool(val, spec.name)
    if spec.kind == "date":
        return date.fromisoformat(val)
    if spec.kind == "timestamptz":
        return datetime.fromisoformat(val.replace("Z", "+00:00"))
    if spec.kind == "jsonb":
        parsed = json.loads(val)
        return json.dumps(parsed)
    raise ValueError(f"Unsupported column kind: {spec.kind}")


def load_and_validate_seed_dir(seed_dir: Path) -> tuple[dict[str, list[dict[str, Any]]], list[str]]:
    """Read, type-check, and referentially validate all seed CSV files."""
    errors: list[str] = []
    records: dict[str, list[dict[str, Any]]] = {}

    for table in SEED_LOAD_ORDER:
        schema = TABLE_SCHEMAS[table]
        csv_path = seed_dir / f"{table}.csv"
        if not csv_path.is_file():
            errors.append(f"Missing seed CSV: {csv_path}")
            continue

        rows: list[dict[str, Any]] = []
        seen_pks: set[str] = set()
        expected_cols = [c.name for c in schema.columns]

        with csv_path.open("r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            if reader.fieldnames != expected_cols:
                errors.append(
                    f"{table}.csv header mismatch: got {reader.fieldnames}, expected {expected_cols}"
                )
                continue

            for idx, raw_row in enumerate(reader, start=2):
                parsed: dict[str, Any] = {}
                try:
                    for col in schema.columns:
                        parsed[col.name] = parse_value(raw_row.get(col.name), col)
                except ValueError as exc:
                    errors.append(f"{table}.csv line {idx}: {exc}")
                    continue

                pk_val = str(parsed[schema.primary_key])
                if pk_val in seen_pks:
                    errors.append(f"{table}.csv line {idx}: duplicate PK {pk_val!r}")
                seen_pks.add(pk_val)
                rows.append(parsed)

        records[table] = rows

    if errors:
        return records, errors

    # Referential integrity & domain checks
    city_ids = {r["city_id"] for r in records["cities"]}
    stop_map = {r["stop_id"]: r for r in records["stops"]}
    op_ids = {r["operator_id"] for r in records["operators"]}
    route_ids = {r["route_id"] for r in records["routes"]}
    bus_map = {r["bus_id"]: r for r in records["buses"]}
    trip_ids = {r["trip_id"] for r in records["trips"]}

    for s in records["stops"]:
        if s["city_id"] not in city_ids:
            errors.append(f"stops.{s['stop_id']}: unknown city_id {s['city_id']}")
        if s["stop_type"] not in VALID_STOP_TYPES:
            errors.append(f"stops.{s['stop_id']}: invalid stop_type {s['stop_type']}")

    for rt in records["routes"]:
        if rt["source_city_id"] == rt["destination_city_id"]:
            errors.append(f"routes.{rt['route_id']}: source and destination city must differ")
        if rt["source_stop_id"] not in stop_map or rt["destination_stop_id"] not in stop_map:
            errors.append(f"routes.{rt['route_id']}: unknown stop reference")
        if rt["distance_km"] <= 0 or rt["estimated_duration_minutes"] <= 0:
            errors.append(f"routes.{rt['route_id']}: non-positive distance/duration")

    for bus in records["buses"]:
        if bus["operator_id"] not in op_ids:
            errors.append(f"buses.{bus['bus_id']}: unknown operator_id {bus['operator_id']}")
        if bus["layout_template"] not in VALID_LAYOUTS:
            errors.append(f"buses.{bus['bus_id']}: invalid layout_template {bus['layout_template']}")

    for tr in records["trips"]:
        if tr["route_id"] not in route_ids:
            errors.append(f"trips.{tr['trip_id']}: unknown route_id {tr['route_id']}")
        if tr["bus_id"] not in bus_map:
            errors.append(f"trips.{tr['trip_id']}: unknown bus_id {tr['bus_id']}")
        if tr["operator_id"] not in op_ids:
            errors.append(f"trips.{tr['trip_id']}: unknown operator_id {tr['operator_id']}")
        if tr["arrival_time"] <= tr["departure_time"]:
            errors.append(f"trips.{tr['trip_id']}: arrival_time must be after departure_time")
        if tr["trip_status"] not in VALID_TRIP_STATUSES:
            errors.append(f"trips.{tr['trip_id']}: invalid trip_status {tr['trip_status']}")
        if tr["base_fare"] < 0:
            errors.append(f"trips.{tr['trip_id']}: negative base_fare")

    seen_trip_labels: set[tuple[str, str]] = set()
    seat_counts: dict[str, int] = {}
    for ts in records["trip_seats"]:
        if ts["trip_id"] not in trip_ids:
            errors.append(f"trip_seats.{ts['trip_seat_id']}: unknown trip_id {ts['trip_id']}")
        key = (ts["trip_id"], ts["seat_label"])
        if key in seen_trip_labels:
            errors.append(f"trip_seats: duplicate (trip_id, seat_label) {key}")
        seen_trip_labels.add(key)
        if ts["deck"] not in VALID_DECKS:
            errors.append(f"trip_seats.{ts['trip_seat_id']}: invalid deck {ts['deck']}")
        if ts["seat_type"] not in VALID_SEAT_TYPES:
            errors.append(f"trip_seats.{ts['trip_seat_id']}: invalid seat_type {ts['seat_type']}")
        if ts["seat_status"] not in VALID_SEAT_STATUSES:
            errors.append(f"trip_seats.{ts['trip_seat_id']}: invalid seat_status {ts['seat_status']}")
        if ts["fare_amount"] < 0:
            errors.append(f"trip_seats.{ts['trip_seat_id']}: negative fare_amount")
        seat_counts[ts["trip_id"]] = seat_counts.get(ts["trip_id"], 0) + 1

    for tr in records["trips"]:
        expected_total = bus_map[tr["bus_id"]]["total_seats"]
        actual_total = seat_counts.get(tr["trip_id"], 0)
        if actual_total != expected_total:
            errors.append(
                f"trips.{tr['trip_id']}: expected {expected_total} seats, found {actual_total}"
            )

    for p in records["passengers"]:
        if not (1 <= p["age"] <= 120):
            errors.append(f"passengers.{p['passenger_id']}: age out of range {p['age']}")

    return records, errors
