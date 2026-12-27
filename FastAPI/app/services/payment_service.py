"""BusPay TEST PAYMENT SIMULATOR service, webhook verification, and atomic booking confirmation."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError, ConflictError, ForbiddenError, NotFoundError
from app.core.security import sign_webhook_payload, verify_webhook_signature
from app.db.models import (
    Booking,
    BookingPassenger,
    BookingSeat,
    PaymentAttempt,
    PaymentTransaction,
    SeatHold,
    TripSeat,
    User,
    WebhookDeliveryLog,
)
from app.domain.ids import new_payment_reference
from app.repositories.events import (
    append_booking_event,
    append_outbox_event,
    append_passenger_event,
    append_payment_event,
    append_seat_event,
)
from app.schemas.booking import (
    CreatePaymentRequest,
    PaymentAttemptOut,
    PaymentOut,
    PaymentWebhookPayload,
    SimulatePaymentRequest,
)
from app.services.notification_service import create_notification


def _to_payment_out(db: Session, pt: PaymentTransaction) -> PaymentOut:
    booking = db.get(Booking, pt.booking_id)
    attempts = list(
        db.scalars(
            select(PaymentAttempt)
            .where(PaymentAttempt.payment_transaction_id == pt.payment_transaction_id)
            .order_by(PaymentAttempt.attempt_number.asc())
        ).all()
    )
    return PaymentOut(
        payment_transaction_id=str(pt.payment_transaction_id),
        payment_reference=pt.payment_reference,
        booking_id=str(pt.booking_id),
        booking_reference=booking.booking_reference if booking else "",
        amount=pt.amount,
        refunded_amount=pt.refunded_amount,
        currency=pt.currency.strip(),
        payment_method=pt.payment_method,
        payment_status=pt.payment_status,
        simulator_provider=pt.simulator_provider,
        checkout_expires_at=pt.checkout_expires_at,
        paid_at=pt.paid_at,
        created_at=pt.created_at,
        updated_at=pt.updated_at,
        attempts=[
            PaymentAttemptOut(
                payment_attempt_id=str(a.payment_attempt_id),
                attempt_number=a.attempt_number,
                payment_method=a.payment_method,
                test_instrument_ref=a.test_instrument_ref,
                simulated_scenario=a.simulated_scenario,
                attempt_status=a.attempt_status,
                gateway_response_code=a.gateway_response_code,
                gateway_message=a.gateway_message,
                attempted_at=a.attempted_at,
                completed_at=a.completed_at,
            )
            for a in attempts
        ],
    )


def create_payment_session(db: Session, user: User, body: CreatePaymentRequest) -> PaymentOut:
    if body.idempotency_key:
        existing = db.scalar(
            select(PaymentTransaction).where(PaymentTransaction.idempotency_key == body.idempotency_key)
        )
        if existing is not None:
            if existing.user_id != user.user_id:
                raise ConflictError("IDEMPOTENCY_CONFLICT", "Idempotency key already used.")
            return _to_payment_out(db, existing)

    booking = db.scalar(
        select(Booking).where(Booking.booking_id == UUID(body.booking_id)).with_for_update()
    )
    if booking is None:
        raise NotFoundError("BOOKING_NOT_FOUND", "Booking not found.")
    if booking.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError()
    if booking.booking_status != "PENDING_PAYMENT":
        raise ConflictError("BOOKING_NOT_PAYABLE", f"Booking status is {booking.booking_status}.")

    # Reuse existing open payment session for this booking if still valid
    open_pt = db.scalar(
        select(PaymentTransaction)
        .where(
            PaymentTransaction.booking_id == booking.booking_id,
            PaymentTransaction.payment_status.in_(["CREATED", "PENDING"]),
        )
        .order_by(PaymentTransaction.created_at.desc())
    )
    now = datetime.now(timezone.utc)
    if open_pt is not None and open_pt.checkout_expires_at > now:
        return _to_payment_out(db, open_pt)

    settings = get_settings()
    pt = PaymentTransaction(
        payment_reference=new_payment_reference(),
        booking_id=booking.booking_id,
        user_id=user.user_id,
        amount=booking.net_amount,
        refunded_amount=Decimal("0.00"),
        currency="INR",
        payment_status="CREATED",
        simulator_provider="BUSPAY_TEST_SIMULATOR",
        idempotency_key=body.idempotency_key,
        checkout_expires_at=now + timedelta(minutes=settings.seat_hold_ttl_minutes),
    )
    db.add(pt)
    db.flush()
    append_payment_event(
        db,
        payment_transaction_id=pt.payment_transaction_id,
        booking_id=booking.booking_id,
        event_type="PAYMENT_SESSION_CREATED",
        previous_status=None,
        new_status="CREATED",
        amount=pt.amount,
        actor_type="PASSENGER",
        actor_id=str(user.user_id),
        reason="Created BusPay TEST SIMULATOR checkout session.",
    )
    db.commit()
    db.refresh(pt)
    return _to_payment_out(db, pt)


def get_payment(db: Session, payment_id: UUID, user: User) -> PaymentOut:
    pt = db.get(PaymentTransaction, payment_id)
    if pt is None:
        raise NotFoundError("PAYMENT_NOT_FOUND", "Payment transaction not found.")
    if pt.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError()
    return _to_payment_out(db, pt)


def process_payment_webhook(
    db: Session,
    *,
    raw_body: bytes,
    signature_header: str | None,
    payload: PaymentWebhookPayload,
) -> dict[str, str | bool]:
    """Authoritative webhook verifier. ONLY verified SUCCESS confirms a booking."""
    sig_ok = verify_webhook_signature(raw_body, signature_header)
    now = datetime.now(timezone.utc)

    # Check idempotency FIRST
    prior_log = db.scalar(
        select(WebhookDeliveryLog).where(
            WebhookDeliveryLog.idempotency_key == payload.idempotency_key
        )
    )
    if prior_log is not None:
        return {
            "accepted": True,
            "duplicate": True,
            "status": "DUPLICATE_IGNORED",
            "message": "Duplicate webhook safely ignored by idempotency key.",
        }

    pt = db.scalar(
        select(PaymentTransaction)
        .where(PaymentTransaction.payment_reference == payload.payment_reference)
        .with_for_update()
    )
    if not sig_ok:
        db.add(
            WebhookDeliveryLog(
                idempotency_key=payload.idempotency_key,
                event_type=payload.event_type,
                payment_transaction_id=pt.payment_transaction_id if pt else None,
                signature_valid=False,
                processing_status="REJECTED",
                http_status=401,
                payload_json=json.loads(raw_body.decode("utf-8")),
                error_message="Invalid HMAC webhook signature.",
                processed_at=now,
            )
        )
        db.commit()
        raise AppError("INVALID_SIGNATURE", "Webhook signature verification failed.", status_code=401)

    if pt is None:
        db.add(
            WebhookDeliveryLog(
                idempotency_key=payload.idempotency_key,
                event_type=payload.event_type,
                payment_transaction_id=None,
                signature_valid=True,
                processing_status="REJECTED",
                http_status=404,
                payload_json=json.loads(raw_body.decode("utf-8")),
                error_message="Unknown payment reference.",
                processed_at=now,
            )
        )
        db.commit()
        raise NotFoundError("PAYMENT_NOT_FOUND", "Unknown payment reference.")

    booking = db.scalar(select(Booking).where(Booking.booking_id == pt.booking_id).with_for_update())
    if (
        booking is None
        or booking.booking_reference != payload.booking_reference
        or payload.currency.upper() != pt.currency.strip().upper()
        or Decimal(str(payload.amount)) != Decimal(str(pt.amount))
    ):
        db.add(
            WebhookDeliveryLog(
                idempotency_key=payload.idempotency_key,
                event_type=payload.event_type,
                payment_transaction_id=pt.payment_transaction_id,
                signature_valid=True,
                processing_status="REJECTED",
                http_status=422,
                payload_json=json.loads(raw_body.decode("utf-8")),
                error_message="Amount, currency, or booking reference mismatch.",
                processed_at=now,
            )
        )
        db.commit()
        raise AppError("WEBHOOK_MISMATCH", "Payment webhook details do not match authoritative record.", status_code=422)

    prev_pay_status = pt.payment_status
    new_status = payload.result_status

    # Do not regress a already-succeeded payment on late failed/pending webhooks
    if prev_pay_status in {"SUCCESS", "PARTIALLY_REFUNDED", "REFUNDED"}:
        db.add(
            WebhookDeliveryLog(
                idempotency_key=payload.idempotency_key,
                event_type=payload.event_type,
                payment_transaction_id=pt.payment_transaction_id,
                signature_valid=True,
                processing_status="DUPLICATE_IGNORED",
                http_status=200,
                payload_json=json.loads(raw_body.decode("utf-8")),
                error_message="Payment already finalized.",
                processed_at=now,
            )
        )
        db.commit()
        return {"accepted": True, "duplicate": True, "status": "DUPLICATE_IGNORED", "message": "Payment already succeeded."}

    pt.payment_status = new_status
    if payload.payment_method:
        pt.payment_method = payload.payment_method
    if new_status == "SUCCESS":
        pt.paid_at = now

    append_payment_event(
        db,
        payment_transaction_id=pt.payment_transaction_id,
        booking_id=booking.booking_id,
        event_type=f"PAYMENT_{new_status}",
        previous_status=prev_pay_status,
        new_status=new_status,
        amount=pt.amount,
        actor_type="BUSPAY_WEBHOOK",
        reason=payload.gateway_message or f"BusPay simulator returned {new_status}.",
        idempotency_key=f"payev-{payload.idempotency_key}",
    )

    if new_status == "SUCCESS":
        # Atomically confirm booking, all passenger tickets, seat allocations, and trip seats
        prev_b = booking.booking_status
        booking.booking_status = "CONFIRMED"
        booking.confirmed_at = now
        if booking.hold_id:
            hold = db.scalar(select(SeatHold).where(SeatHold.hold_id == booking.hold_id).with_for_update())
            if hold is not None:
                hold.status = "CONVERTED"

        passengers = list(
            db.scalars(
                select(BookingPassenger)
                .where(BookingPassenger.booking_id == booking.booking_id)
                .with_for_update()
            ).all()
        )
        for bp in passengers:
            prev_p = bp.passenger_status
            bp.passenger_status = "CONFIRMED"
            append_passenger_event(
                db,
                booking_passenger_id=bp.booking_passenger_id,
                booking_id=booking.booking_id,
                ticket_id=bp.ticket_id,
                event_type="TICKET_CONFIRMED",
                previous_status=prev_p,
                new_status="CONFIRMED",
                actor_type="BUSPAY_WEBHOOK",
                reason="Confirmed after verified BusPay SUCCESS.",
            )
            bs = db.scalar(
                select(BookingSeat)
                .where(
                    BookingSeat.booking_passenger_id == bp.booking_passenger_id,
                    BookingSeat.is_active.is_(True),
                )
                .with_for_update()
            )
            if bs is not None:
                bs.allocation_status = "CONFIRMED"
            ts = db.scalar(select(TripSeat).where(TripSeat.trip_seat_id == bp.trip_seat_id).with_for_update())
            if ts is not None:
                prev_s = ts.seat_status
                ts.seat_status = "BOOKED"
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
                    event_type="SEAT_CONFIRMED",
                    previous_status=prev_s,
                    new_status="BOOKED",
                    actor_type="BUSPAY_WEBHOOK",
                    reason="Seat booked on verified payment SUCCESS.",
                )

        append_booking_event(
            db,
            booking_id=booking.booking_id,
            booking_reference=booking.booking_reference,
            event_type="BOOKING_CONFIRMED",
            previous_status=prev_b,
            new_status="CONFIRMED",
            actor_type="BUSPAY_WEBHOOK",
            reason=f"Verified BusPay simulator payment {pt.payment_reference}.",
            metadata={"payment_reference": pt.payment_reference},
        )
        append_outbox_event(
            db,
            aggregate_type="booking",
            aggregate_id=str(booking.booking_id),
            event_type="TICKETS_ISSUED",
            payload={"booking_reference": booking.booking_reference},
        )
        create_notification(
            db,
            user_id=booking.user_id,
            audience_role="passenger",
            notification_type="BOOKING_CONFIRMED",
            title=f"Booking {booking.booking_reference} Confirmed",
            message=f"Simulated BusPay payment succeeded (INR {pt.amount:.2f}). Your PDF and PNG ticket cards are ready.",
            related_entity_type="booking",
            related_entity_id=booking.booking_reference,
        )
    elif new_status in {"FAILED", "DECLINED", "EXPIRED"}:
        # Release temporary seat holds so seats are never stranded on failed checkout
        prev_b = booking.booking_status
        if new_status == "EXPIRED":
            booking.booking_status = "EXPIRED"
        else:
            booking.booking_status = "FAILED"
        if booking.hold_id:
            hold = db.scalar(select(SeatHold).where(SeatHold.hold_id == booking.hold_id).with_for_update())
            if hold is not None and hold.status == "ACTIVE":
                hold.status = "EXPIRED" if new_status == "EXPIRED" else "RELEASED"

        allocs = list(
            db.scalars(
                select(BookingSeat)
                .where(BookingSeat.booking_id == booking.booking_id, BookingSeat.is_active.is_(True))
                .with_for_update()
            ).all()
        )
        for bs in allocs:
            bs.allocation_status = "RELEASED"
            bs.is_active = False
            bs.released_at = now
            ts = db.scalar(select(TripSeat).where(TripSeat.trip_seat_id == bs.trip_seat_id).with_for_update())
            if ts is not None and ts.seat_status == "HELD":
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
                    booking_passenger_id=bs.booking_passenger_id,
                    event_type=f"SEAT_RELEASED_PAYMENT_{new_status}",
                    previous_status="HELD",
                    new_status="AVAILABLE",
                    actor_type="BUSPAY_WEBHOOK",
                    reason=f"Released hold after payment {new_status}.",
                )
        append_booking_event(
            db,
            booking_id=booking.booking_id,
            booking_reference=booking.booking_reference,
            event_type=f"BOOKING_PAYMENT_{new_status}",
            previous_status=prev_b,
            new_status=booking.booking_status,
            actor_type="BUSPAY_WEBHOOK",
            reason=f"BusPay simulator returned {new_status}; booking NOT confirmed.",
        )

    db.add(
        WebhookDeliveryLog(
            idempotency_key=payload.idempotency_key,
            event_type=payload.event_type,
            payment_transaction_id=pt.payment_transaction_id,
            signature_valid=True,
            processing_status="ACCEPTED",
            http_status=200,
            payload_json=json.loads(raw_body.decode("utf-8")),
            processed_at=now,
        )
    )
    db.commit()
    return {
        "accepted": True,
        "duplicate": False,
        "status": "ACCEPTED",
        "payment_status": pt.payment_status,
        "booking_status": booking.booking_status,
    }


def simulate_payment_attempt(
    db: Session, user: User, payment_id: UUID, body: SimulatePaymentRequest
) -> PaymentOut:
    """Record a synthetic BusPay attempt and deliver a signed internal webhook."""
    pt = db.get(PaymentTransaction, payment_id)
    if pt is None:
        raise NotFoundError("PAYMENT_NOT_FOUND", "Payment session not found.")
    if pt.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError()

    if body.idempotency_key:
        existing_att = db.scalar(
            select(PaymentAttempt).where(PaymentAttempt.idempotency_key == body.idempotency_key)
        )
        if existing_att is not None:
            return _to_payment_out(db, pt)

    booking = db.get(Booking, pt.booking_id)
    next_num = int(
        db.scalar(
            select(func.coalesce(func.max(PaymentAttempt.attempt_number), 0)).where(
                PaymentAttempt.payment_transaction_id == pt.payment_transaction_id
            )
        )
        or 0
    ) + 1
    now = datetime.now(timezone.utc)
    scenario = body.simulated_scenario
    msg_map = {
        "SUCCESS": "BusPay TEST SIMULATOR: Payment succeeded.",
        "FAILED": "BusPay TEST SIMULATOR: Simulated bank network failure.",
        "PENDING": "BusPay TEST SIMULATOR: Payment awaiting confirmation (stays PENDING).",
        "DECLINED": "BusPay TEST SIMULATOR: Synthetic instrument declined.",
        "EXPIRED": "BusPay TEST SIMULATOR: Checkout session expired.",
    }
    code_map = {
        "SUCCESS": "SIM_000",
        "FAILED": "SIM_500",
        "PENDING": "SIM_102",
        "DECLINED": "SIM_402",
        "EXPIRED": "SIM_408",
    }

    attempt = PaymentAttempt(
        payment_transaction_id=pt.payment_transaction_id,
        attempt_number=next_num,
        payment_method=body.payment_method,
        test_instrument_ref=body.test_instrument_ref.strip(),
        simulated_scenario=scenario,
        attempt_status=scenario,
        gateway_response_code=code_map[scenario],
        gateway_message=msg_map[scenario],
        idempotency_key=body.idempotency_key,
        attempted_at=now,
        completed_at=None if scenario == "PENDING" else now,
    )
    db.add(attempt)
    db.commit()

    idem_key = body.idempotency_key or f"simwh-{pt.payment_reference}-att{next_num}-{scenario}"
    wh_payload = PaymentWebhookPayload(
        idempotency_key=idem_key,
        event_type=f"payment.{scenario.lower()}",
        payment_reference=pt.payment_reference,
        booking_reference=booking.booking_reference,
        amount=pt.amount,
        currency=pt.currency.strip(),
        result_status=scenario,
        payment_method=body.payment_method,
        gateway_message=msg_map[scenario],
    )
    raw_body = wh_payload.model_dump_json().encode("utf-8")
    sig = sign_webhook_payload(raw_body)
    process_payment_webhook(db, raw_body=raw_body, signature_header=sig, payload=wh_payload)

    db.refresh(pt)
    return _to_payment_out(db, pt)
