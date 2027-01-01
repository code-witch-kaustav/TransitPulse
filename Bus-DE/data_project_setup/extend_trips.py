"""Idempotently schedule rolling future trips + AVAILABLE trip_seats in Neon `raw.*`.

Clones the 19 canonical daily schedules (all 14 West Bengal corridors) from the
seeded `2026-12-28` trips plus `TRP-20261229-025` (`SLG-KOL`) without modifying
any existing trips, seats, bookings, or event-history rows.

Usage (from repo root):
    .venv\\Scripts\\python.exe -m data_project_setup.extend_trips --start 2027-01-01 --end 2027-01-31
"""

from __future__ import annotations

import argparse
import os
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import psycopg
from dotenv import load_dotenv
from psycopg.types.json import Jsonb

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)

TEMPLATE_DATE = date(2026, 12, 28)
EXTRA_TEMPLATE_TRIP_IDS = ("TRP-20261229-025",)  # SLG-KOL return corridor


def _database_url() -> str:
    url = (os.getenv("DATABASE_URL") or os.getenv("NEON_DATABASE_URL") or "").strip()
    if not url:
        raise RuntimeError("DATABASE_URL or NEON_DATABASE_URL must be configured in .env.")
    return url


def _daterange(start: date, end: date) -> list[date]:
    if end < start:
        raise ValueError(f"--end ({end}) must be >= --start ({start}).")
    days = (end - start).days + 1
    return [start + timedelta(days=i) for i in range(days)]


def _load_templates(cur: psycopg.Cursor[Any]) -> list[dict[str, Any]]:
    cur.execute(
        """
        SELECT
            trip_id, route_id, bus_id, operator_id, journey_date,
            departure_time, arrival_time, base_fare, currency,
            boarding_points, dropping_points
        FROM raw.trips
        WHERE journey_date = %s OR trip_id = ANY(%s)
        ORDER BY route_id, departure_time
        """,
        (TEMPLATE_DATE, list(EXTRA_TEMPLATE_TRIP_IDS)),
    )
    trip_rows = cur.fetchall()
    if not trip_rows:
        raise RuntimeError(f"No template trips found for {TEMPLATE_DATE} / {EXTRA_TEMPLATE_TRIP_IDS}.")

    templates: list[dict[str, Any]] = []
    for row in trip_rows:
        (
            trip_id, route_id, bus_id, operator_id, journey_date,
            departure_time, arrival_time, base_fare, currency,
            boarding_points, dropping_points,
        ) = row
        cur.execute(
            """
            SELECT
                seat_label, seat_type, deck, row_num, col_num,
                is_window, is_aisle, is_ladies_reserved, fare_amount, currency
            FROM raw.trip_seats
            WHERE trip_id = %s
            ORDER BY deck, row_num, col_num, seat_label
            """,
            (trip_id,),
        )
        seats = cur.fetchall()
        templates.append(
            {
                "template_trip_id": trip_id,
                "route_id": route_id,
                "bus_id": bus_id,
                "operator_id": operator_id,
                "template_date": journey_date,
                "departure_time": departure_time,
                "arrival_time": arrival_time,
                "base_fare": base_fare,
                "currency": currency,
                "boarding_points": boarding_points,
                "dropping_points": dropping_points,
                "seats": seats,
            }
        )
    return templates


def extend_trips(start: date, end: date, *, dry_run: bool = False) -> tuple[int, int]:
    target_dates = _daterange(start, end)
    with psycopg.connect(_database_url()) as conn:
        with conn.cursor() as cur:
            templates = _load_templates(cur)
            cur.execute(
                """
                SELECT route_id, bus_id, departure_time
                FROM raw.trips
                WHERE journey_date BETWEEN %s AND %s
                """,
                (start, end),
            )
            existing_keys = {(r[0], r[1], r[2]) for r in cur.fetchall()}

            new_trips: list[tuple[Any, ...]] = []
            new_seats: list[tuple[Any, ...]] = []

            for target in target_dates:
                date_tag = target.strftime("%Y%m%d")
                for idx, tpl in enumerate(templates, start=1):
                    delta = timedelta(days=(target - tpl["template_date"]).days)
                    dep_time = tpl["departure_time"] + delta
                    arr_time = tpl["arrival_time"] + delta
                    key = (tpl["route_id"], tpl["bus_id"], dep_time)
                    if key in existing_keys:
                        continue

                    new_trip_id = f"TRP-{date_tag}-{100 + idx:03d}"
                    new_trips.append(
                        (
                            new_trip_id,
                            tpl["route_id"],
                            tpl["bus_id"],
                            tpl["operator_id"],
                            target,
                            dep_time,
                            arr_time,
                            tpl["base_fare"],
                            tpl["currency"],
                            "SCHEDULED",
                            Jsonb(tpl["boarding_points"]),
                            Jsonb(tpl["dropping_points"]),
                        )
                    )
                    for seat in tpl["seats"]:
                        (
                            seat_label, seat_type, deck, row_num, col_num,
                            is_window, is_aisle, is_ladies_reserved, fare_amount, currency,
                        ) = seat
                        new_seats.append(
                            (
                                f"TS-{new_trip_id}-{seat_label}",
                                new_trip_id,
                                seat_label,
                                seat_type,
                                deck,
                                row_num,
                                col_num,
                                is_window,
                                is_aisle,
                                is_ladies_reserved,
                                fare_amount,
                                currency,
                                "AVAILABLE",
                                1,
                            )
                        )
                    existing_keys.add(key)

            if dry_run:
                print(f"[DRY RUN] Would insert {len(new_trips)} trips and {len(new_seats)} trip_seats for {start}..{end}.")
                return len(new_trips), len(new_seats)

            if new_trips:
                cur.executemany(
                    """
                    INSERT INTO raw.trips (
                        trip_id, route_id, bus_id, operator_id, journey_date,
                        departure_time, arrival_time, base_fare, currency,
                        trip_status, boarding_points, dropping_points
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (trip_id) DO NOTHING
                    """,
                    new_trips,
                )
            if new_seats:
                cur.executemany(
                    """
                    INSERT INTO raw.trip_seats (
                        trip_seat_id, trip_id, seat_label, seat_type, deck,
                        row_num, col_num, is_window, is_aisle, is_ladies_reserved,
                        fare_amount, currency, seat_status, version
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (trip_seat_id) DO NOTHING
                    """,
                    new_seats,
                )
            conn.commit()
            print(f"Inserted {len(new_trips)} trips and {len(new_seats)} AVAILABLE trip_seats for {start}..{end}.")
            return len(new_trips), len(new_seats)


def main() -> None:
    parser = argparse.ArgumentParser(description="Schedule rolling upcoming trips in Neon raw.trips/raw.trip_seats.")
    parser.add_argument("--start", type=date.fromisoformat, required=True, help="Start date (YYYY-MM-DD).")
    parser.add_argument("--end", type=date.fromisoformat, required=True, help="End date inclusive (YYYY-MM-DD).")
    parser.add_argument("--dry-run", action="store_true", help="Print counts without writing to Neon.")
    args = parser.parse_args()
    extend_trips(args.start, args.end, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
