"""Seat map and temporary seat-hold endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_idempotency_key, get_optional_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.seats import SeatHoldRequest, SeatHoldResponse, TripSeatMapResponse
from app.services import seat_service

router = APIRouter(tags=["seats"])


@router.get("/trips/{trip_id}/seats", response_model=TripSeatMapResponse)
def trip_seats(
    trip_id: str,
    group_size: int = Query(default=3, ge=1, le=10),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    return seat_service.get_trip_seat_map(
        db, trip_id=trip_id, current_user=user, group_size=group_size
    )


@router.get("/seat-holds/active", response_model=SeatHoldResponse | None)
def active_hold(
    trip_id: str = Query(..., min_length=1),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return seat_service.get_active_seat_hold(db, user, trip_id)


@router.post("/seat-holds", response_model=SeatHoldResponse, status_code=201)
def hold_seats(
    body: SeatHoldRequest,
    user: User = Depends(get_current_user),
    idem_header: str | None = Depends(get_idempotency_key),
    db: Session = Depends(get_db),
):
    if not body.idempotency_key and idem_header:
        body.idempotency_key = idem_header
    return seat_service.create_seat_hold(db, user, body)


@router.delete("/seat-holds/{hold_id}")
def release_hold(
    hold_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return seat_service.release_seat_hold(db, user, hold_id)
