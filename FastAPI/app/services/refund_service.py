"""Configurable refund policy lookup, passenger-level cancellation requests, and merchant decisions."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.db.models import (
    Booking,
    BookingPassenger,
    BookingSeat,
    PaymentTransaction,
    RefundPolicy,
    RefundRequest,
    RefundTransaction,
    Trip,
    TripSeat,
    User,
)
from app.domain.aggregation import aggregate_booking_status
from app.domain.ids import new_refund_reference, new_simulator_refund_ref
from app.domain.policy import PolicyTier, evaluate_refund_eligibility
from app.repositories.events import (
    append_booking_event,
    append_outbox_event,
    append_passenger_event,
    append_payment_event,
    append_refund_event,
    append_seat_event,
)
from app.schemas.booking import (
    CreateRefundRequestBody,
    MerchantRefundDecisionBody,
    RefundEligibilityOut,
    RefundRequestOut,
)
from app.services.notification_service import create_notification, notify_all_merchants


def _load_active_tiers(db: Session) -> list[PolicyTier]:
    rows = list(
        db.scalars(select(RefundPolicy).where(RefundPolicy.is_active.is_(True))).all()
    )
    return [
        PolicyTier(
            policy_id=str(r.policy_id),
            policy_code=r.policy_code,
            policy_name=r.policy_name,
            min_hours_before_departure=r.min_hours_before_departure,
            max_hours_before_departure=r.max_hours_before_departure,
            refund_percent=r.refund_percent,
            is_provisional=r.is_provisional,
        )
        for r in rows
    ]


def _to_refund_out(db: Session, rr: RefundRequest) -> RefundRequestOut:
    booking = db.get(Booking, rr.booking_id)
    bp = db.get(BookingPassenger, rr.booking_passenger_id) if rr.booking_passenger_id else None
    pt = db.get(PaymentTransaction, rr.payment_transaction_id)
    return RefundRequestOut(
        refund_request_id=str(rr.refund_request_id),
        refund_reference=rr.refund_reference,
        booking_id=str(rr.booking_id),
        booking_reference=booking.booking_reference if booking else "",
        booking_passenger_id=str(rr.booking_passenger_id) if rr.booking_passenger_id else None,
        ticket_id=bp.ticket_id if bp else None,
        passenger_name=bp.passenger_name if bp else None,
        payment_transaction_id=str(rr.payment_transaction_id),
        payment_reference=pt.payment_reference if pt else None,
        requested_amount=rr.requested_amount,
        eligible_amount=rr.eligible_amount,
        currency=rr.currency.strip(),
        refund_percent_applied=rr.refund_percent_applied,
        policy_explanation=rr.policy_explanation,
        reason=rr.reason,
        refund_status=rr.refund_status,
        merchant_decision_reason=rr.merchant_decision_reason,
        requested_at=rr.requested_at,
        reviewed_at=rr.reviewed_at,
    )


def check_passenger_refund_eligibility(
    db: Session, *, booking_id: UUID, booking_passenger_id: UUID, user: User
) -> RefundEligibilityOut:
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise NotFoundError("BOOKING_NOT_FOUND", "Booking not found.")
    if booking.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError()

    bp = db.get(BookingPassenger, booking_passenger_id)
    if bp is None or bp.booking_id != booking.booking_id:
        raise NotFoundError("PASSENGER_NOT_FOUND", "Passenger ticket not found on this booking.")

    trip = db.get(Trip, booking.trip_id)
    pt = db.scalar(
        select(PaymentTransaction)
        .where(PaymentTransaction.booking_id == booking.booking_id)
        .order_by(PaymentTransaction.created_at.desc())
    )
    pay_status = pt.payment_status if pt else "CREATED"
    res = evaluate_refund_eligibility(
        passenger_status=bp.passenger_status,
        payment_status=pay_status,
        passenger_fare=bp.fare_amount,
        departure_time=trip.departure_time,
        policy_tiers=_load_active_tiers(db),
    )
    return RefundEligibilityOut(
        booking_id=str(booking.booking_id),
        booking_reference=booking.booking_reference,
        booking_passenger_id=str(bp.booking_passenger_id),
        ticket_id=bp.ticket_id,
        passenger_name=bp.passenger_name,
        seat_label=bp.seat_label,
        fare_amount=bp.fare_amount,
        eligible=res.eligible,
        reason=res.reason,
        hours_before_departure=res.hours_before_departure,
        refund_percent=res.refund_percent,
        eligible_amount=res.eligible_amount,
        policy_code=res.policy_code,
        policy_explanation=res.policy_explanation,
        is_provisional=res.is_provisional,
    )


def create_passenger_cancellation_refund_request(
    db: Session, user: User, body: CreateRefundRequestBody
) -> RefundRequestOut:
    """Passenger-level cancellation + PENDING_APPROVAL refund request.

    Cancelling Passenger A NEVER cancels Passenger B or C in the same parent booking.
    """
    if not body.confirm_cancellation:
        raise AppError("CONFIRMATION_REQUIRED", "Explicit user confirmation is required.", status_code=422)

    if body.idempotency_key:
        existing = db.scalar(
            select(RefundRequest).where(RefundRequest.idempotency_key == body.idempotency_key)
        )
        if existing is not None:
            return _to_refund_out(db, existing)

    booking = db.scalar(
        select(Booking).where(Booking.booking_id == UUID(body.booking_id)).with_for_update()
    )
    if booking is None:
        raise NotFoundError("BOOKING_NOT_FOUND", "Booking not found.")
    if booking.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError()

    bp = db.scalar(
        select(BookingPassenger)
        .where(
            BookingPassenger.booking_passenger_id == UUID(body.booking_passenger_id),
            BookingPassenger.booking_id == booking.booking_id,
        )
        .with_for_update()
    )
    if bp is None:
        raise NotFoundError("PASSENGER_NOT_FOUND", "Passenger ticket not found on this booking.")

    pt = db.scalar(
        select(PaymentTransaction)
        .where(
            PaymentTransaction.booking_id == booking.booking_id,
            PaymentTransaction.payment_status.in_(["SUCCESS", "PARTIALLY_REFUNDED"]),
        )
        .order_by(PaymentTransaction.created_at.desc())
        .with_for_update()
    )
    if pt is None:
        raise ConflictError("NO_PAID_TRANSACTION", "No verified successful payment exists for this booking.")

    trip = db.get(Trip, booking.trip_id)
    elig = evaluate_refund_eligibility(
        passenger_status=bp.passenger_status,
        payment_status=pt.payment_status,
        passenger_fare=bp.fare_amount,
        departure_time=trip.departure_time,
        policy_tiers=_load_active_tiers(db),
    )
    if not elig.eligible:
        raise ConflictError("REFUND_INELIGIBLE", elig.reason, details={"policy": elig.policy_explanation})

    now = datetime.now(timezone.utc)
    # 1. Cancel ONLY this passenger ticket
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
        actor_type="PASSENGER",
        actor_id=str(user.user_id),
        reason=body.reason,
    )

    # 2. Release ONLY this passenger's seat allocation
    bs = db.scalar(
        select(BookingSeat)
        .where(
            BookingSeat.booking_passenger_id == bp.booking_passenger_id,
            BookingSeat.is_active.is_(True),
        )
        .with_for_update()
    )
    if bs is not None:
        bs.allocation_status = "CANCELLED"
        bs.is_active = False
        bs.released_at = now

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
            event_type="SEAT_RELEASED_PARTIAL_CANCEL",
            previous_status=prev_s,
            new_status="AVAILABLE",
            actor_type="PASSENGER",
            actor_id=str(user.user_id),
            reason=f"Passenger {bp.ticket_id} cancelled; other passengers remain confirmed.",
        )

    # 3. Recompute parent booking aggregate status
    all_passengers = list(
        db.scalars(select(BookingPassenger).where(BookingPassenger.booking_id == booking.booking_id)).all()
    )
    prev_b = booking.booking_status
    booking.booking_status = aggregate_booking_status(
        [p.passenger_status for p in all_passengers], booking.booking_status
    )
    if booking.booking_status == "CANCELLED":
        booking.cancelled_at = now

    append_booking_event(
        db,
        booking_id=booking.booking_id,
        booking_reference=booking.booking_reference,
        event_type="PASSENGER_CANCELLED_UPDATE",
        previous_status=prev_b,
        new_status=booking.booking_status,
        actor_type="PASSENGER",
        actor_id=str(user.user_id),
        reason=f"Cancelled Ticket {bp.ticket_id}: {body.reason}",
        metadata={"ticket_id": bp.ticket_id, "seat_label": bp.seat_label},
    )

    # 4. Create PENDING_APPROVAL refund request for merchant review
    rr = RefundRequest(
        refund_reference=new_refund_reference(),
        booking_id=booking.booking_id,
        booking_passenger_id=bp.booking_passenger_id,
        payment_transaction_id=pt.payment_transaction_id,
        requested_by_user_id=user.user_id,
        policy_id=UUID(elig.policy_id) if elig.policy_id else None,
        requested_amount=elig.eligible_amount,
        eligible_amount=elig.eligible_amount,
        currency="INR",
        refund_percent_applied=elig.refund_percent,
        policy_explanation=elig.policy_explanation,
        reason=body.reason,
        refund_status="PENDING_APPROVAL",
        idempotency_key=body.idempotency_key,
        requested_at=now,
    )
    db.add(rr)
    db.flush()
    append_refund_event(
        db,
        refund_request_id=rr.refund_request_id,
        booking_id=booking.booking_id,
        booking_passenger_id=bp.booking_passenger_id,
        event_type="REFUND_REQUESTED",
        previous_status=None,
        new_status="PENDING_APPROVAL",
        amount=rr.eligible_amount,
        actor_type="PASSENGER",
        actor_id=str(user.user_id),
        reason=body.reason,
        metadata={"ticket_id": bp.ticket_id, "policy_code": elig.policy_code},
    )
    append_outbox_event(
        db,
        aggregate_type="refund_request",
        aggregate_id=str(rr.refund_request_id),
        event_type="REFUND_PENDING_APPROVAL",
        payload={"refund_reference": rr.refund_reference, "eligible_amount": str(rr.eligible_amount)},
    )
    notify_all_merchants(
        db,
        notification_type="REFUND_REQUESTED",
        title=f"New Refund Request {rr.refund_reference}",
        message=f"Ticket {bp.ticket_id} ({booking.booking_reference}) — INR {rr.eligible_amount:.2f} awaiting review.",
        related_entity_type="refund_request",
        related_entity_id=str(rr.refund_request_id),
    )
    create_notification(
        db,
        user_id=user.user_id,
        audience_role="passenger",
        notification_type="REFUND_REQUESTED",
        title=f"Cancellation Recorded — {bp.ticket_id}",
        message=f"Seat {bp.seat_label} released. Refund request {rr.refund_reference} (INR {rr.eligible_amount:.2f}) is pending merchant approval.",
        related_entity_type="refund_request",
        related_entity_id=str(rr.refund_request_id),
    )
    db.commit()
    db.refresh(rr)
    return _to_refund_out(db, rr)


def list_user_refund_requests(db: Session, user: User) -> list[RefundRequestOut]:
    rows = list(
        db.scalars(
            select(RefundRequest)
            .where(RefundRequest.requested_by_user_id == user.user_id)
            .order_by(RefundRequest.requested_at.desc())
        ).all()
    )
    return [_to_refund_out(db, r) for r in rows]


def merchant_decide_refund(
    db: Session, merchant: User, refund_request_id: UUID, body: MerchantRefundDecisionBody
) -> RefundRequestOut:
    """Role-protected merchant approval/rejection with revalidation and simulated refund tx."""
    rr = db.scalar(
        select(RefundRequest)
        .where(RefundRequest.refund_request_id == refund_request_id)
        .with_for_update()
    )
    if rr is None:
        raise NotFoundError("REFUND_NOT_FOUND", "Refund request not found.")
    if rr.refund_status != "PENDING_APPROVAL":
        raise ConflictError("ALREADY_REVIEWED", f"Refund request is already {rr.refund_status}.")

    now = datetime.now(timezone.utc)
    booking = db.scalar(select(Booking).where(Booking.booking_id == rr.booking_id).with_for_update())
    pt = db.scalar(
        select(PaymentTransaction)
        .where(PaymentTransaction.payment_transaction_id == rr.payment_transaction_id)
        .with_for_update()
    )

    if body.decision == "REJECT":
        rr.refund_status = "REJECTED"
        rr.reviewed_by_user_id = merchant.user_id
        rr.merchant_decision_reason = body.reason
        rr.reviewed_at = now
        append_refund_event(
            db,
            refund_request_id=rr.refund_request_id,
            booking_id=rr.booking_id,
            booking_passenger_id=rr.booking_passenger_id,
            event_type="REFUND_REJECTED",
            previous_status="PENDING_APPROVAL",
            new_status="REJECTED",
            amount=rr.eligible_amount,
            actor_type=merchant.role.upper(),
            actor_id=str(merchant.user_id),
            reason=body.reason,
        )
        create_notification(
            db,
            user_id=rr.requested_by_user_id,
            audience_role="passenger",
            notification_type="REFUND_REJECTED",
            title=f"Refund {rr.refund_reference} Rejected",
            message=f"Reason: {body.reason}",
            related_entity_type="refund_request",
            related_entity_id=str(rr.refund_request_id),
        )
        db.commit()
        db.refresh(rr)
        return _to_refund_out(db, rr)

    # APPROVE path: revalidate remaining refundable amount
    remaining = Decimal(str(pt.amount)) - Decimal(str(pt.refunded_amount))
    if Decimal(str(rr.eligible_amount)) > remaining:
        raise ConflictError(
            "REFUND_EXCEEDS_BALANCE",
            f"Requested refund INR {rr.eligible_amount} exceeds remaining refundable balance INR {remaining}.",
        )

    rr.refund_status = "APPROVED"
    rr.reviewed_by_user_id = merchant.user_id
    rr.merchant_decision_reason = body.reason
    rr.reviewed_at = now
    append_refund_event(
        db,
        refund_request_id=rr.refund_request_id,
        booking_id=rr.booking_id,
        booking_passenger_id=rr.booking_passenger_id,
        event_type="REFUND_APPROVED",
        previous_status="PENDING_APPROVAL",
        new_status="APPROVED",
        amount=rr.eligible_amount,
        actor_type=merchant.role.upper(),
        actor_id=str(merchant.user_id),
        reason=body.reason,
    )

    tx_status = "FAILED" if body.simulate_failure else "REFUNDED"
    rtx = RefundTransaction(
        refund_request_id=rr.refund_request_id,
        payment_transaction_id=pt.payment_transaction_id,
        booking_id=rr.booking_id,
        simulator_refund_ref=new_simulator_refund_ref(),
        amount=rr.eligible_amount,
        currency="INR",
        refund_tx_status=tx_status,
        gateway_message=(
            "BusPay TEST SIMULATOR: Refund failed (simulated)."
            if body.simulate_failure
            else "BusPay TEST SIMULATOR: Refund credited (simulated)."
        ),
        processed_at=now,
        idempotency_key=f"rtx-{rr.refund_request_id}",
    )
    db.add(rtx)

    rr.refund_status = tx_status
    append_refund_event(
        db,
        refund_request_id=rr.refund_request_id,
        booking_id=rr.booking_id,
        booking_passenger_id=rr.booking_passenger_id,
        event_type=f"REFUND_{tx_status}",
        previous_status="APPROVED",
        new_status=tx_status,
        amount=rr.eligible_amount,
        actor_type="BUSPAY_SIMULATOR",
        reason=rtx.gateway_message,
    )

    if tx_status == "REFUNDED":
        prev_ps = pt.payment_status
        pt.refunded_amount = Decimal(str(pt.refunded_amount)) + Decimal(str(rr.eligible_amount))
        pt.payment_status = "REFUNDED" if pt.refunded_amount >= pt.amount else "PARTIALLY_REFUNDED"
        booking.refunded_amount = Decimal(str(booking.refunded_amount)) + Decimal(str(rr.eligible_amount))
        append_payment_event(
            db,
            payment_transaction_id=pt.payment_transaction_id,
            booking_id=booking.booking_id,
            event_type="PAYMENT_REFUNDED",
            previous_status=prev_ps,
            new_status=pt.payment_status,
            amount=rr.eligible_amount,
            actor_type="BUSPAY_SIMULATOR",
            reason=f"Simulated refund {rtx.simulator_refund_ref}.",
        )

    create_notification(
        db,
        user_id=rr.requested_by_user_id,
        audience_role="passenger",
        notification_type=f"REFUND_{tx_status}",
        title=f"Refund {rr.refund_reference} {tx_status}",
        message=rtx.gateway_message or "",
        related_entity_type="refund_request",
        related_entity_id=str(rr.refund_request_id),
    )
    db.commit()
    db.refresh(rr)
    return _to_refund_out(db, rr)
