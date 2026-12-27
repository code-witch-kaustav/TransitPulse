"""Booking creation, passenger-level lookup, cancellation, and atomic event-history service."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import generate_opaque_qr_token
from app.db.models import (
    Booking,
    BookingEventHistory,
    BookingPassenger,
    BookingSeat,
    Bus,
    City,
    Operator,
    PaymentTransaction,
    Route,
    SeatHold,
    Trip,
    TripSeat,
    User,
)
from app.domain.aggregation import aggregate_booking_status
from app.domain.ids import new_booking_reference, new_ticket_id
from app.repositories.events import (
    append_booking_event,
    append_outbox_event,
    append_passenger_event,
    append_seat_event,
)
from app.schemas.booking import (
    BookingDetailOut,
    BookingEventOut,
    BookingPassengerOut,
    CreateBookingRequest,
)
from app.services.notification_service import create_notification


def build_booking_detail(
    db: Session, booking: Booking, include_history: bool = True
) -> BookingDetailOut:
    trip = db.get(Trip, booking.trip_id)
    route = db.get(Route, trip.route_id)
    bus = db.get(Bus, trip.bus_id)
    op = db.get(Operator, trip.operator_id)
    cities = {c.city_id: c.city_name for c in db.scalars(select(City)).all()}
    passengers = list(
        db.scalars(
            select(BookingPassenger)
            .where(BookingPassenger.booking_id == booking.booking_id)
            .order_by(BookingPassenger.ticket_id.asc())
        ).all()
    )
    payment = db.scalar(
        select(PaymentTransaction)
        .where(PaymentTransaction.booking_id == booking.booking_id)
        .order_by(PaymentTransaction.created_at.desc())
    )
    events: list[BookingEventOut] = []
    if include_history:
        rows = list(
            db.scalars(
                select(BookingEventHistory)
                .where(BookingEventHistory.booking_id == booking.booking_id)
                .order_by(BookingEventHistory.ingestion_seq.asc())
            ).all()
        )
        events = [
            BookingEventOut(
                event_id=str(e.event_id),
                ingestion_seq=e.ingestion_seq,
                event_type=e.event_type,
                previous_status=e.previous_status,
                new_status=e.new_status,
                event_timestamp=e.event_timestamp,
                actor_type=e.actor_type,
                reason=e.reason,
            )
            for e in rows
        ]

    src_name = cities.get(route.source_city_id, route.source_city_id)
    dst_name = cities.get(route.destination_city_id, route.destination_city_id)
    return BookingDetailOut(
        booking_id=str(booking.booking_id),
        booking_reference=booking.booking_reference,
        trip_id=booking.trip_id,
        route_label=f"{src_name} → {dst_name}",
        source_city_name=src_name,
        destination_city_name=dst_name,
        operator_name=op.operator_name,
        bus_name=bus.bus_name,
        bus_type=bus.bus_type,
        departure_time=trip.departure_time,
        arrival_time=trip.arrival_time,
        boarding_point_name=booking.boarding_point_name,
        dropping_point_name=booking.dropping_point_name,
        booking_status=booking.booking_status,
        passenger_count=booking.passenger_count,
        gross_amount=booking.gross_amount,
        discount_amount=booking.discount_amount,
        net_amount=booking.net_amount,
        refunded_amount=booking.refunded_amount,
        currency=booking.currency.strip(),
        contact_email=booking.contact_email,
        contact_phone=booking.contact_phone,
        confirmed_at=booking.confirmed_at,
        cancelled_at=booking.cancelled_at,
        created_at=booking.created_at,
        updated_at=booking.updated_at,
        payment_transaction_id=str(payment.payment_transaction_id) if payment else None,
        payment_reference=payment.payment_reference if payment else None,
        payment_status=payment.payment_status if payment else None,
        passengers=[
            BookingPassengerOut(
                booking_passenger_id=str(p.booking_passenger_id),
                ticket_id=p.ticket_id,
                trip_seat_id=p.trip_seat_id,
                seat_label=p.seat_label,
                passenger_name=p.passenger_name,
                passenger_age=p.passenger_age,
                passenger_gender=p.passenger_gender,
                contact_phone=p.contact_phone,
                fare_amount=p.fare_amount,
                currency=p.currency.strip(),
                passenger_status=p.passenger_status,
                cancelled_at=p.cancelled_at,
            )
            for p in passengers
        ],
        event_history=events,
    )


def create_booking(db: Session, user: User, body: CreateBookingRequest) -> BookingDetailOut:
    """Create parent booking + child passenger tickets + active seat allocations atomically."""
    if body.idempotency_key:
        existing = db.scalar(
            select(Booking).where(Booking.idempotency_key == body.idempotency_key)
        )
        if existing is not None:
            if existing.user_id != user.user_id:
                raise ConflictError("IDEMPOTENCY_CONFLICT", "Idempotency key already used.")
            return build_booking_detail(db, existing)

    hold_uuid = UUID(body.hold_id)
    requested_seat_ids = [p.trip_seat_id for p in body.passengers]
    if len(set(requested_seat_ids)) != len(requested_seat_ids):
        raise AppError("DUPLICATE_PASSENGER_SEAT", "Each passenger must have a unique seat.", status_code=422)

    try:
        hold = db.scalar(
            select(SeatHold).where(SeatHold.hold_id == hold_uuid).with_for_update()
        )
        if hold is None:
            raise NotFoundError("HOLD_NOT_FOUND", "Seat hold not found.")
        if hold.user_id != user.user_id:
            raise ForbiddenError("Seat hold does not belong to the authenticated user.")
        if hold.trip_id != body.trip_id:
            raise AppError("HOLD_TRIP_MISMATCH", "Seat hold does not match requested trip.", status_code=422)
        if hold.status != "ACTIVE":
            raise ConflictError("HOLD_NOT_ACTIVE", f"Seat hold is {hold.status}; please select seats again.")
        now = datetime.now(timezone.utc)
        if hold.expires_at < now:
            hold.status = "EXPIRED"
            db.commit()
            raise ConflictError("HOLD_EXPIRED", "Your temporary seat hold has expired.")
        if set(requested_seat_ids) != set(hold.seat_ids):
            raise AppError(
                "HOLD_SEAT_MISMATCH",
                "Passenger seats must exactly match the active seat hold.",
                status_code=422,
            )

        locked_seats = {
            s.trip_seat_id: s
            for s in db.scalars(
                select(TripSeat)
                .where(TripSeat.trip_seat_id.in_(requested_seat_ids))
                .order_by(TripSeat.trip_seat_id)
                .with_for_update()
            ).all()
        }
        for sid in requested_seat_ids:
            seat = locked_seats.get(sid)
            if seat is None or seat.seat_status != "HELD" or seat.held_by_hold_id != hold.hold_id:
                raise ConflictError("SEAT_HOLD_INVALID", f"Seat {sid} is no longer held by this session.")

        gross = sum((locked_seats[sid].fare_amount for sid in requested_seat_ids), Decimal("0.00"))
        booking_ref = new_booking_reference()
        booking = Booking(
            booking_reference=booking_ref,
            user_id=user.user_id,
            trip_id=body.trip_id,
            boarding_stop_id=body.boarding_stop_id,
            dropping_stop_id=body.dropping_stop_id,
            boarding_point_name=body.boarding_point_name,
            dropping_point_name=body.dropping_point_name,
            hold_id=hold.hold_id,
            booking_status="PENDING_PAYMENT",
            passenger_count=len(body.passengers),
            gross_amount=gross,
            discount_amount=Decimal("0.00"),
            net_amount=gross,
            refunded_amount=Decimal("0.00"),
            currency="INR",
            idempotency_key=body.idempotency_key,
            contact_email=str(body.contact_email),
            contact_phone=body.contact_phone,
        )
        db.add(booking)
        db.flush()

        for idx, p_in in enumerate(body.passengers, start=1):
            seat = locked_seats[p_in.trip_seat_id]
            ticket_id = new_ticket_id(booking_ref, idx)
            _, qr_hash, nonce = generate_opaque_qr_token(ticket_id)
            bp = BookingPassenger(
                booking_id=booking.booking_id,
                ticket_id=ticket_id,
                passenger_profile_id=UUID(p_in.passenger_profile_id) if p_in.passenger_profile_id else None,
                trip_seat_id=seat.trip_seat_id,
                seat_label=seat.seat_label,
                passenger_name=p_in.passenger_name.strip(),
                passenger_age=p_in.passenger_age,
                passenger_gender=p_in.passenger_gender,
                contact_phone=p_in.contact_phone,
                fare_amount=seat.fare_amount,
                currency="INR",
                passenger_status="PENDING_PAYMENT",
                qr_token_hash=qr_hash,
                qr_token_nonce=nonce,
            )
            db.add(bp)
            db.flush()

            bs = BookingSeat(
                booking_id=booking.booking_id,
                booking_passenger_id=bp.booking_passenger_id,
                trip_id=body.trip_id,
                trip_seat_id=seat.trip_seat_id,
                seat_label=seat.seat_label,
                allocation_status="HELD",
                is_active=True,
                allocated_at=now,
            )
            db.add(bs)

            append_passenger_event(
                db,
                booking_passenger_id=bp.booking_passenger_id,
                booking_id=booking.booking_id,
                ticket_id=ticket_id,
                event_type="TICKET_CREATED_PENDING",
                previous_status=None,
                new_status="PENDING_PAYMENT",
                actor_type="PASSENGER",
                actor_id=str(user.user_id),
                reason="Created passenger ticket awaiting BusPay verification.",
            )

        append_booking_event(
            db,
            booking_id=booking.booking_id,
            booking_reference=booking.booking_reference,
            event_type="BOOKING_CREATED",
            previous_status=None,
            new_status="PENDING_PAYMENT",
            actor_type="PASSENGER",
            actor_id=str(user.user_id),
            reason=f"Created pending booking for {len(body.passengers)} passenger(s).",
            metadata={"trip_id": body.trip_id, "gross_amount": str(gross)},
        )
        append_outbox_event(
            db,
            aggregate_type="booking",
            aggregate_id=str(booking.booking_id),
            event_type="BOOKING_CREATED_PENDING",
            payload={"booking_reference": booking.booking_reference, "net_amount": str(gross)},
        )
        db.commit()
        db.refresh(booking)
        return build_booking_detail(db, booking)
    except (AppError, ConflictError, ForbiddenError, NotFoundError):
        db.rollback()
        raise


def list_my_bookings(db: Session, user: User) -> list[BookingDetailOut]:
    bookings = list(
        db.scalars(
            select(Booking)
            .where(Booking.user_id == user.user_id)
            .order_by(Booking.created_at.desc())
        ).all()
    )
    return [build_booking_detail(db, b, include_history=False) for b in bookings]


def get_booking_for_user(db: Session, booking_id_or_ref: str, user: User) -> BookingDetailOut:
    booking = None
    if booking_id_or_ref.startswith("BK-"):
        booking = db.scalar(select(Booking).where(Booking.booking_reference == booking_id_or_ref))
    else:
        try:
            booking = db.get(Booking, UUID(booking_id_or_ref))
        except ValueError:
            booking = db.scalar(select(Booking).where(Booking.booking_reference == booking_id_or_ref))
    if booking is None:
        raise NotFoundError("BOOKING_NOT_FOUND", f"Booking {booking_id_or_ref} was not found.")
    if booking.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError()
    return build_booking_detail(db, booking)


def cancel_booking_all_passengers(db: Session, booking_id: UUID, user: User, reason: str) -> BookingDetailOut:
    """Cancel a booking atomically (records booking, passenger, and seat history)."""
    booking = db.scalar(select(Booking).where(Booking.booking_id == booking_id).with_for_update())
    if booking is None:
        raise NotFoundError("BOOKING_NOT_FOUND", "Booking not found.")
    if booking.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError()
    if booking.booking_status == "CANCELLED":
        return build_booking_detail(db, booking)

    now = datetime.now(timezone.utc)
    prev_b = booking.booking_status
    passengers = list(
        db.scalars(
            select(BookingPassenger)
            .where(BookingPassenger.booking_id == booking.booking_id)
            .with_for_update()
        ).all()
    )
    for bp in passengers:
        if bp.passenger_status != "CANCELLED":
            prev_p = bp.passenger_status
            bp.passenger_status = "CANCELLED"
            bp.cancelled_at = now
            append_passenger_event(
                db,
                booking_passenger_id=bp.booking_passenger_id,
                booking_id=booking.booking_id,
                ticket_id=bp.ticket_id,
                event_type="PASSENGER_CANCELLED",
                previous_status=prev_p,
                new_status="CANCELLED",
                actor_type=user.role.upper(),
                actor_id=str(user.user_id),
                reason=reason,
            )
            seat_alloc = db.scalar(
                select(BookingSeat).where(
                    BookingSeat.booking_passenger_id == bp.booking_passenger_id,
                    BookingSeat.is_active.is_(True),
                ).with_for_update()
            )
            if seat_alloc is not None:
                seat_alloc.allocation_status = "CANCELLED"
                seat_alloc.is_active = False
                seat_alloc.released_at = now
            ts = db.scalar(select(TripSeat).where(TripSeat.trip_seat_id == bp.trip_seat_id).with_for_update())
            if ts is not None and ts.seat_status in {"BOOKED", "HELD"}:
                prev_s = ts.seat_status
                ts.seat_status = "AVAILABLE"
                ts.held_by_hold_id = None
                ts.held_by_user_id = None
                ts.hold_expires_at = None
                ts.version += 1
                append_seat_event(
                    db,
                    trip_id=ts.trip_id,
                    trip_seat_id=ts.trip_seat_id,
                    booking_id=booking.booking_id,
                    booking_passenger_id=bp.booking_passenger_id,
                    event_type="SEAT_RELEASED_CANCEL",
                    previous_status=prev_s,
                    new_status="AVAILABLE",
                    actor_type=user.role.upper(),
                    actor_id=str(user.user_id),
                    reason=reason,
                )

    booking.booking_status = aggregate_booking_status(
        [p.passenger_status for p in passengers], booking.booking_status
    )
    booking.cancelled_at = now
    append_booking_event(
        db,
        booking_id=booking.booking_id,
        booking_reference=booking.booking_reference,
        event_type="BOOKING_CANCELLED",
        previous_status=prev_b,
        new_status=booking.booking_status,
        actor_type=user.role.upper(),
        actor_id=str(user.user_id),
        reason=reason,
    )
    create_notification(
        db,
        user_id=booking.user_id,
        audience_role="passenger",
        notification_type="BOOKING_CANCELLED",
        title=f"Booking {booking.booking_reference} Cancelled",
        message=f"All passengers cancelled. Reason: {reason}",
        related_entity_type="booking",
        related_entity_id=booking.booking_reference,
    )
    db.commit()
    db.refresh(booking)
    return build_booking_detail(db, booking)


def reactivate_booking_for_history_test(
    db: Session, booking_id: UUID, user: User, reason: str
) -> BookingDetailOut:
    """Controlled reactivation supporting the mandatory CONFIRMED -> CANCELLED -> CONFIRMED
    append-only event-history acceptance test. Gated behind ALLOW_TEST_REACTIVATION + admin/owner.
    """
    settings = get_settings()
    if not settings.allow_test_reactivation:
        raise ForbiddenError("Booking reactivation is disabled by policy.")

    booking = db.scalar(select(Booking).where(Booking.booking_id == booking_id).with_for_update())
    if booking is None:
        raise NotFoundError("BOOKING_NOT_FOUND", "Booking not found.")
    if user.role != "admin" and booking.user_id != user.user_id:
        raise ForbiddenError()
    if booking.booking_status != "CANCELLED":
        raise ConflictError("INVALID_STATE", "Only CANCELLED bookings can be reactivated in this controlled flow.")

    now = datetime.now(timezone.utc)
    passengers = list(
        db.scalars(
            select(BookingPassenger)
            .where(BookingPassenger.booking_id == booking.booking_id)
            .with_for_update()
        ).all()
    )
    # Re-lock and verify every seat is still free before reactivating
    seats = {
        s.trip_seat_id: s
        for s in db.scalars(
            select(TripSeat)
            .where(TripSeat.trip_seat_id.in_([p.trip_seat_id for p in passengers]))
            .order_by(TripSeat.trip_seat_id)
            .with_for_update()
        ).all()
    }
    unavailable = [s.seat_label for s in seats.values() if s.seat_status != "AVAILABLE"]
    if unavailable:
        raise ConflictError("SEATS_UNAVAILABLE", f"Cannot reactivate; seats already taken: {unavailable}")

    for bp in passengers:
        seat = seats[bp.trip_seat_id]
        prev_s = seat.seat_status
        seat.seat_status = "BOOKED"
        seat.version += 1
        append_seat_event(
            db,
            trip_id=seat.trip_id,
            trip_seat_id=seat.trip_seat_id,
            booking_id=booking.booking_id,
            booking_passenger_id=bp.booking_passenger_id,
            event_type="SEAT_REBOOKED_REACTIVATE",
            previous_status=prev_s,
            new_status="BOOKED",
            actor_type=user.role.upper(),
            actor_id=str(user.user_id),
            reason=reason,
        )
        db.add(
            BookingSeat(
                booking_id=booking.booking_id,
                booking_passenger_id=bp.booking_passenger_id,
                trip_id=seat.trip_id,
                trip_seat_id=seat.trip_seat_id,
                seat_label=seat.seat_label,
                allocation_status="CONFIRMED",
                is_active=True,
                allocated_at=now,
            )
        )
        prev_p = bp.passenger_status
        bp.passenger_status = "CONFIRMED"
        bp.cancelled_at = None
        append_passenger_event(
            db,
            booking_passenger_id=bp.booking_passenger_id,
            booking_id=booking.booking_id,
            ticket_id=bp.ticket_id,
            event_type="PASSENGER_REACTIVATED",
            previous_status=prev_p,
            new_status="CONFIRMED",
            actor_type=user.role.upper(),
            actor_id=str(user.user_id),
            reason=reason,
        )

    prev_b = booking.booking_status
    booking.booking_status = "CONFIRMED"
    booking.confirmed_at = now
    append_booking_event(
        db,
        booking_id=booking.booking_id,
        booking_reference=booking.booking_reference,
        event_type="BOOKING_REACTIVATED",
        previous_status=prev_b,
        new_status="CONFIRMED",
        actor_type=user.role.upper(),
        actor_id=str(user.user_id),
        reason=reason,
    )
    db.commit()
    db.refresh(booking)
    return build_booking_detail(db, booking)
