"""Seat inventory and hold schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class SeatOut(BaseModel):
    trip_seat_id: str
    seat_label: str
    seat_type: str
    deck: str
    row_num: int
    col_num: int
    is_window: bool
    is_aisle: bool
    is_ladies_reserved: bool
    fare_amount: Decimal
    currency: str
    seat_status: str
    hold_expires_at: datetime | None = None
    held_by_me: bool = False


class TripSeatMapResponse(BaseModel):
    trip_id: str
    bus_name: str
    bus_type: str
    layout_template: str
    has_upper_deck: bool
    total_seats: int
    available_seats: int
    lower_deck: list[SeatOut]
    upper_deck: list[SeatOut]
    adjacent_suggestions: list[list[str]]


class SeatHoldRequest(BaseModel):
    trip_id: str
    seat_ids: list[str] = Field(min_length=1, max_length=10)
    idempotency_key: str | None = Field(default=None, max_length=128)


class SeatHoldResponse(BaseModel):
    hold_id: str
    trip_id: str
    seat_ids: list[str]
    seat_labels: list[str]
    total_fare: Decimal
    currency: str = "INR"
    status: str
    expires_at: datetime
