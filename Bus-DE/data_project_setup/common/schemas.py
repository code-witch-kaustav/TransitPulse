"""Declarative table schemas and load order for Bus Booking seed CSVs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

ColumnKind = Literal[
    "text",
    "uuid",
    "smallint",
    "integer",
    "bigint",
    "numeric",
    "boolean",
    "date",
    "timestamptz",
    "jsonb",
    "char3",
]


@dataclass(frozen=True)
class ColumnSpec:
    name: str
    kind: ColumnKind
    nullable: bool = False


@dataclass(frozen=True)
class TableSchema:
    name: str
    primary_key: str
    columns: tuple[ColumnSpec, ...]


SEED_LOAD_ORDER: tuple[str, ...] = (
    "cities",
    "stops",
    "operators",
    "routes",
    "buses",
    "trips",
    "trip_seats",
    "passengers",
)

TABLE_SCHEMAS: dict[str, TableSchema] = {
    "cities": TableSchema(
        name="cities",
        primary_key="city_id",
        columns=(
            ColumnSpec("city_id", "text"),
            ColumnSpec("city_name", "text"),
            ColumnSpec("state", "text"),
            ColumnSpec("is_hub", "boolean"),
        ),
    ),
    "stops": TableSchema(
        name="stops",
        primary_key="stop_id",
        columns=(
            ColumnSpec("stop_id", "text"),
            ColumnSpec("city_id", "text"),
            ColumnSpec("stop_name", "text"),
            ColumnSpec("landmark", "text", nullable=True),
            ColumnSpec("stop_type", "text"),
            ColumnSpec("latitude", "numeric", nullable=True),
            ColumnSpec("longitude", "numeric", nullable=True),
            ColumnSpec("is_active", "boolean"),
        ),
    ),
    "operators": TableSchema(
        name="operators",
        primary_key="operator_id",
        columns=(
            ColumnSpec("operator_id", "text"),
            ColumnSpec("operator_code", "text"),
            ColumnSpec("operator_name", "text"),
            ColumnSpec("contact_email", "text", nullable=True),
            ColumnSpec("contact_phone", "text", nullable=True),
            ColumnSpec("rating", "numeric"),
            ColumnSpec("is_active", "boolean"),
        ),
    ),
    "routes": TableSchema(
        name="routes",
        primary_key="route_id",
        columns=(
            ColumnSpec("route_id", "text"),
            ColumnSpec("route_code", "text"),
            ColumnSpec("source_city_id", "text"),
            ColumnSpec("destination_city_id", "text"),
            ColumnSpec("source_stop_id", "text"),
            ColumnSpec("destination_stop_id", "text"),
            ColumnSpec("distance_km", "numeric"),
            ColumnSpec("estimated_duration_minutes", "integer"),
            ColumnSpec("is_active", "boolean"),
        ),
    ),
    "buses": TableSchema(
        name="buses",
        primary_key="bus_id",
        columns=(
            ColumnSpec("bus_id", "text"),
            ColumnSpec("operator_id", "text"),
            ColumnSpec("registration_ref", "text"),
            ColumnSpec("bus_name", "text"),
            ColumnSpec("bus_type", "text"),
            ColumnSpec("layout_template", "text"),
            ColumnSpec("total_seats", "integer"),
            ColumnSpec("has_upper_deck", "boolean"),
            ColumnSpec("amenities", "jsonb"),
            ColumnSpec("is_active", "boolean"),
        ),
    ),
    "trips": TableSchema(
        name="trips",
        primary_key="trip_id",
        columns=(
            ColumnSpec("trip_id", "text"),
            ColumnSpec("route_id", "text"),
            ColumnSpec("bus_id", "text"),
            ColumnSpec("operator_id", "text"),
            ColumnSpec("journey_date", "date"),
            ColumnSpec("departure_time", "timestamptz"),
            ColumnSpec("arrival_time", "timestamptz"),
            ColumnSpec("base_fare", "numeric"),
            ColumnSpec("currency", "char3"),
            ColumnSpec("trip_status", "text"),
            ColumnSpec("boarding_points", "jsonb"),
            ColumnSpec("dropping_points", "jsonb"),
        ),
    ),
    "trip_seats": TableSchema(
        name="trip_seats",
        primary_key="trip_seat_id",
        columns=(
            ColumnSpec("trip_seat_id", "text"),
            ColumnSpec("trip_id", "text"),
            ColumnSpec("seat_label", "text"),
            ColumnSpec("seat_type", "text"),
            ColumnSpec("deck", "text"),
            ColumnSpec("row_num", "smallint"),
            ColumnSpec("col_num", "smallint"),
            ColumnSpec("is_window", "boolean"),
            ColumnSpec("is_aisle", "boolean"),
            ColumnSpec("is_ladies_reserved", "boolean"),
            ColumnSpec("fare_amount", "numeric"),
            ColumnSpec("currency", "char3"),
            ColumnSpec("seat_status", "text"),
        ),
    ),
    "passengers": TableSchema(
        name="passengers",
        primary_key="passenger_id",
        columns=(
            ColumnSpec("passenger_id", "uuid"),
            ColumnSpec("owner_user_id", "uuid", nullable=True),
            ColumnSpec("full_name", "text"),
            ColumnSpec("age", "smallint"),
            ColumnSpec("gender", "text", nullable=True),
            ColumnSpec("phone", "text", nullable=True),
            ColumnSpec("email", "text", nullable=True),
            ColumnSpec("id_type", "text", nullable=True),
            ColumnSpec("id_reference_masked", "text", nullable=True),
            ColumnSpec("is_saved_profile", "boolean"),
        ),
    ),
}

ALL_RAW_TABLES: tuple[str, ...] = (
    "users",
    "passengers",
    "cities",
    "stops",
    "operators",
    "routes",
    "buses",
    "trips",
    "trip_seats",
    "seat_holds",
    "bookings",
    "booking_passengers",
    "booking_seats",
    "ticket_documents",
    "refund_policies",
    "payment_transactions",
    "payment_attempts",
    "refund_requests",
    "refund_transactions",
    "notifications",
    "webhook_delivery_logs",
    "outbox_events",
    "event_ingestion_counters",
    "booking_event_history",
    "passenger_event_history",
    "seat_allocation_history",
    "payment_event_history",
    "refund_event_history",
    "trip_event_history",
)

EVENT_HISTORY_TABLES: tuple[str, ...] = (
    "booking_event_history",
    "passenger_event_history",
    "seat_allocation_history",
    "payment_event_history",
    "refund_event_history",
    "trip_event_history",
)
