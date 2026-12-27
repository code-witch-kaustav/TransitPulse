"""Concurrency-safe seat hold expiry cleanup and adjacent-seat suggestion helpers."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import SeatHold, TripSeat
from app.repositories.events import append_seat_event


def release_expired_holds(db: Session, trip_id: str | None = None) -> int:
    """Safely release ONLY `HELD` seats whose `hold_expires_at < now()`.

    Never touches `BOOKED` or `BLOCKED` seats.
    """
    now = datetime.now(timezone.utc)
    stmt = select(TripSeat).where(
        TripSeat.seat_status == "HELD",
        TripSeat.hold_expires_at.is_not(None),
        TripSeat.hold_expires_at < now,
    )
    if trip_id:
        stmt = stmt.where(TripSeat.trip_id == trip_id)
    stmt = stmt.order_by(TripSeat.trip_seat_id).with_for_update(skip_locked=True)

    expired_seats = list(db.scalars(stmt).all())
    if not expired_seats:
        return 0

    hold_ids = {s.held_by_hold_id for s in expired_seats if s.held_by_hold_id is not None}
    for seat in expired_seats:
        prev = seat.seat_status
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
            event_type="HOLD_EXPIRED",
            previous_status=prev,
            new_status="AVAILABLE",
            actor_type="SYSTEM",
            reason="Temporary seat hold expired.",
        )

    if hold_ids:
        holds = list(
            db.scalars(
                select(SeatHold)
                .where(SeatHold.hold_id.in_(hold_ids), SeatHold.status == "ACTIVE")
                .with_for_update()
            ).all()
        )
        for hold in holds:
            hold.status = "EXPIRED"

    return len(expired_seats)


def suggest_adjacent_seats(
    seats: list[TripSeat], group_size: int = 3
) -> list[list[str]]:
    """Suggest contiguous available seat labels on the same deck and row."""
    if group_size < 2:
        return []
    by_deck_row: dict[tuple[str, int], list[TripSeat]] = defaultdict(list)
    for s in seats:
        if s.seat_status == "AVAILABLE":
            by_deck_row[(s.deck, s.row_num)].append(s)

    suggestions: list[list[str]] = []
    for (_deck, _row), row_seats in sorted(by_deck_row.items()):
        row_seats.sort(key=lambda x: x.col_num)
        for i in range(len(row_seats) - group_size + 1):
            window = row_seats[i : i + group_size]
            if all(
                window[j + 1].col_num - window[j].col_num == 1
                for j in range(group_size - 1)
            ):
                suggestions.append([s.seat_label for s in window])
                if len(suggestions) >= 3:
                    return suggestions
    return suggestions
