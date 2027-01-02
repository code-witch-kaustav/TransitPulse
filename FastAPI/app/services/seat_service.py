"""Seat map retrieval and atomic all-or-nothing multi-seat hold service."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, ConflictError, NotFoundError
from app.db.models import Bus, SeatHold, Trip, TripSeat, User
from app.repositories.events import append_seat_event
from app.repositories.seats import release_expired_holds, suggest_adjacent_seats
from app.schemas.seats import SeatHoldRequest, SeatHoldResponse, SeatOut, TripSeatMapResponse


def get_trip_seat_map(
    db: Session,
    trip_id: str,
    current_user: User | None = None,
    group_size: int = 3,
) -> TripSeatMapResponse:
    if release_expired_holds(db, trip_id=trip_id):
        db.commit()

    row = db.execute(
        select(Trip, Bus).join(Bus, Bus.bus_id == Trip.bus_id).where(Trip.trip_id == trip_id)
    ).first()
    if row is None:
        raise NotFoundError("TRIP_NOT_FOUND", f"Trip {trip_id} was not found.")
    _trip, bus = row

    seats = list(
        db.scalars(
            select(TripSeat)
            .where(TripSeat.trip_id == trip_id)
            .order_by(TripSeat.deck, TripSeat.row_num, TripSeat.col_num)
        ).all()
    )

    def _to_out(s: TripSeat) -> SeatOut:
        return SeatOut(
            trip_seat_id=s.trip_seat_id,
            seat_label=s.seat_label,
            seat_type=s.seat_type,
            deck=s.deck,
            row_num=s.row_num,
            col_num=s.col_num,
            is_window=s.is_window,
            is_aisle=s.is_aisle,
            is_ladies_reserved=s.is_ladies_reserved,
            fare_amount=s.fare_amount,
            currency=s.currency.strip(),
            seat_status=s.seat_status,
            hold_expires_at=s.hold_expires_at,
            held_by_me=bool(
                current_user
                and s.seat_status == "HELD"
                and s.held_by_user_id == current_user.user_id
            ),
        )

    lower = [_to_out(s) for s in seats if s.deck == "LOWER"]
    upper = [_to_out(s) for s in seats if s.deck == "UPPER"]
    available_count = sum(1 for s in seats if s.seat_status == "AVAILABLE")

    return TripSeatMapResponse(
        trip_id=trip_id,
        bus_name=bus.bus_name,
        bus_type=bus.bus_type,
        layout_template=bus.layout_template,
        has_upper_deck=bus.has_upper_deck,
        total_seats=len(seats),
        available_seats=available_count,
        lower_deck=lower,
        upper_deck=upper,
        adjacent_suggestions=suggest_adjacent_seats(seats, group_size=group_size),
    )


def get_active_seat_hold(db: Session, user: User, trip_id: str) -> SeatHoldResponse | None:
    """Return the authenticated user's active unexpired hold for a trip, if any."""
    if release_expired_holds(db, trip_id=trip_id):
        db.commit()

    now = datetime.now(timezone.utc)
    hold = db.scalar(
        select(SeatHold)
        .where(
            SeatHold.trip_id == trip_id,
            SeatHold.user_id == user.user_id,
            SeatHold.status == "ACTIVE",
            SeatHold.expires_at > now,
        )
        .order_by(SeatHold.created_at.desc())
    )
    if hold is None:
        return None

    seats = list(
        db.scalars(
            select(TripSeat)
            .where(
                TripSeat.trip_id == trip_id,
                TripSeat.held_by_hold_id == hold.hold_id,
                TripSeat.held_by_user_id == user.user_id,
                TripSeat.seat_status == "HELD",
            )
            .order_by(TripSeat.deck, TripSeat.row_num, TripSeat.col_num)
        ).all()
    )
    if not seats:
        return None

    return SeatHoldResponse(
        hold_id=str(hold.hold_id),
        trip_id=hold.trip_id,
        seat_ids=[s.trip_seat_id for s in seats],
        seat_labels=[s.seat_label for s in seats],
        total_fare=sum((s.fare_amount for s in seats), Decimal("0.00")),
        status=hold.status,
        expires_at=hold.expires_at,
    )


def create_seat_hold(db: Session, user: User, body: SeatHoldRequest) -> SeatHoldResponse:
    """Atomically hold all requested seats using ordered row locks (all-or-nothing)."""
    unique_seat_ids = sorted(set(body.seat_ids))
    if len(unique_seat_ids) != len(body.seat_ids):
        raise AppError("DUPLICATE_SEATS", "Duplicate seat IDs were submitted.", status_code=422)

    if body.idempotency_key:
        existing = db.scalar(
            select(SeatHold).where(SeatHold.idempotency_key == body.idempotency_key)
        )
        if existing is not None:
            if existing.user_id != user.user_id:
                raise ConflictError("IDEMPOTENCY_CONFLICT", "Idempotency key belongs to another request.")
            seats = list(
                db.scalars(select(TripSeat).where(TripSeat.trip_seat_id.in_(existing.seat_ids))).all()
            )
            return SeatHoldResponse(
                hold_id=str(existing.hold_id),
                trip_id=existing.trip_id,
                seat_ids=list(existing.seat_ids),
                seat_labels=sorted(s.seat_label for s in seats),
                total_fare=sum((s.fare_amount for s in seats), Decimal("0.00")),
                status=existing.status,
                expires_at=existing.expires_at,
            )

    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.seat_hold_ttl_minutes)

    try:
        # Clean expired holds first inside the transaction
        release_expired_holds(db, trip_id=body.trip_id)

        trip = db.get(Trip, body.trip_id)
        if trip is None or trip.trip_status != "SCHEDULED":
            raise NotFoundError("TRIP_UNAVAILABLE", "Trip is not available for booking.")

        # Ordered FOR UPDATE locks eliminate deadlocks and prevent double-holds
        locked_seats = list(
            db.scalars(
                select(TripSeat)
                .where(
                    TripSeat.trip_id == body.trip_id,
                    TripSeat.trip_seat_id.in_(unique_seat_ids),
                )
                .order_by(TripSeat.trip_seat_id)
                .with_for_update()
            ).all()
        )
        if len(locked_seats) != len(unique_seat_ids):
            raise NotFoundError("SEAT_NOT_FOUND", "One or more requested seats do not belong to this trip.")

        unavailable = [s.seat_label for s in locked_seats if s.seat_status != "AVAILABLE"]
        if unavailable:
            db.rollback()
            # Suggest alternatives after rollback
            all_seats = list(db.scalars(select(TripSeat).where(TripSeat.trip_id == body.trip_id)).all())
            raise ConflictError(
                "SEATS_UNAVAILABLE",
                f"Cannot hold requested seats; unavailable: {', '.join(unavailable)}.",
                details={
                    "unavailable_labels": unavailable,
                    "adjacent_suggestions": suggest_adjacent_seats(all_seats, group_size=len(unique_seat_ids)),
                },
            )

        hold = SeatHold(
            trip_id=body.trip_id,
            user_id=user.user_id,
            seat_ids=unique_seat_ids,
            status="ACTIVE",
            idempotency_key=body.idempotency_key,
            expires_at=expires_at,
        )
        db.add(hold)
        db.flush()

        for seat in locked_seats:
            prev = seat.seat_status
            seat.seat_status = "HELD"
            seat.held_by_hold_id = hold.hold_id
            seat.held_by_user_id = user.user_id
            seat.hold_expires_at = expires_at
            seat.version += 1
            append_seat_event(
                db,
                trip_id=body.trip_id,
                trip_seat_id=seat.trip_seat_id,
                booking_id=None,
                booking_passenger_id=None,
                event_type="SEAT_HELD",
                previous_status=prev,
                new_status="HELD",
                actor_type="PASSENGER",
                actor_id=str(user.user_id),
                reason=f"Temporary hold for {settings.seat_hold_ttl_minutes} minutes.",
                metadata={"hold_id": str(hold.hold_id)},
            )

        db.commit()
        return SeatHoldResponse(
            hold_id=str(hold.hold_id),
            trip_id=hold.trip_id,
            seat_ids=unique_seat_ids,
            seat_labels=sorted(s.seat_label for s in locked_seats),
            total_fare=sum((s.fare_amount for s in locked_seats), Decimal("0.00")),
            status=hold.status,
            expires_at=hold.expires_at,
        )
    except (AppError, ConflictError, NotFoundError):
        db.rollback()
        raise


def release_seat_hold(db: Session, user: User, hold_id: UUID) -> dict[str, str | int]:
    hold = db.scalar(select(SeatHold).where(SeatHold.hold_id == hold_id).with_for_update())
    if hold is None:
        raise NotFoundError("HOLD_NOT_FOUND", "Seat hold not found.")
    if hold.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise AppError("FORBIDDEN", "Not allowed to release another user's hold.", status_code=403)
    if hold.status != "ACTIVE":
        return {"hold_id": str(hold_id), "status": hold.status, "released_seats": 0}

    seats = list(
        db.scalars(
            select(TripSeat)
            .where(TripSeat.held_by_hold_id == hold_id, TripSeat.seat_status == "HELD")
            .order_by(TripSeat.trip_seat_id)
            .with_for_update()
        ).all()
    )
    for seat in seats:
        seat.seat_status = "AVAILABLE"
        seat.held_by_hold_id = None
        seat.held_by_user_id = None
        seat.hold_expires_at = None
        seat.version += 1
        append_seat_event(
            db,
            trip_id=seat.trip_id,
            trip_seat_id=seat.trip_seat_id,
            booking_id=None,
            booking_passenger_id=None,
            event_type="HOLD_RELEASED",
            previous_status="HELD",
            new_status="AVAILABLE",
            actor_type="PASSENGER",
            actor_id=str(user.user_id),
            reason="User released seat hold.",
        )
    hold.status = "RELEASED"
    db.commit()
    return {"hold_id": str(hold_id), "status": "RELEASED", "released_seats": len(seats)}
