"""Catalog and search response schemas."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel


class CityOut(BaseModel):
    city_id: str
    city_name: str
    state: str
    is_hub: bool


class StopOut(BaseModel):
    stop_id: str
    city_id: str
    stop_name: str
    landmark: str | None
    stop_type: str


class OperatorOut(BaseModel):
    operator_id: str
    operator_code: str
    operator_name: str
    rating: Decimal


class RouteOut(BaseModel):
    route_id: str
    route_code: str
    source_city_id: str
    source_city_name: str
    destination_city_id: str
    destination_city_name: str
    source_stop_id: str
    destination_stop_id: str
    distance_km: Decimal
    estimated_duration_minutes: int
    min_fare: Decimal | None = None
    upcoming_trips_count: int = 0


class TripSummaryOut(BaseModel):
    trip_id: str
    route_id: str
    source_city_id: str
    source_city_name: str
    destination_city_id: str
    destination_city_name: str
    operator_id: str
    operator_name: str
    operator_rating: Decimal
    bus_id: str
    bus_name: str
    bus_type: str
    layout_template: str
    has_upper_deck: bool
    amenities: list[str]
    journey_date: date
    departure_time: datetime
    arrival_time: datetime
    duration_minutes: int
    base_fare: Decimal
    min_seat_fare: Decimal
    max_seat_fare: Decimal
    currency: str
    trip_status: str
    total_seats: int
    available_seats: int
    boarding_points: list[dict[str, Any]]
    dropping_points: list[dict[str, Any]]


class TripSearchResponse(BaseModel):
    source_city_id: str
    destination_city_id: str
    journey_date: date
    total: int
    trips: list[TripSummaryOut]
