"""Centralized append-only event writers using transaction-safe `raw.next_ingestion_seq`."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.models import (
    BookingEventHistory,
    OutboxEvent,
    PassengerEventHistory,
    PaymentEventHistory,
    RefundEventHistory,
    SeatAllocationHistory,
)


def _alloc_seq(db: Session, stream_name: str) -> int:
    return int(
        db.execute(
            text("SELECT raw.next_ingestion_seq(:stream)"), {"stream": stream_name}
        ).scalar_one()
    )


def append_booking_event(
    db: Session,
    *,
    booking_id: UUID,
    booking_reference: str,
    event_type: str,
    previous_status: str | None,
    new_status: str,
    actor_type: str,
    actor_id: str | None = None,
    reason: str | None = None,
    metadata: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> BookingEventHistory:
    seq = _alloc_seq(db, "booking_event_history")
    ev = BookingEventHistory(
        ingestion_seq=seq,
        booking_id=booking_id,
        booking_reference=booking_reference,
        event_type=event_type,
        previous_status=previous_status,
        new_status=new_status,
        event_timestamp=datetime.now(timezone.utc),
        actor_type=actor_type,
        actor_id=actor_id,
        reason=reason,
        metadata_json=metadata or {},
        idempotency_key=idempotency_key,
    )
    db.add(ev)
    return ev


def append_passenger_event(
    db: Session,
    *,
    booking_passenger_id: UUID,
    booking_id: UUID,
    ticket_id: str,
    event_type: str,
    previous_status: str | None,
    new_status: str,
    actor_type: str,
    actor_id: str | None = None,
    reason: str | None = None,
    metadata: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> PassengerEventHistory:
    seq = _alloc_seq(db, "passenger_event_history")
    ev = PassengerEventHistory(
        ingestion_seq=seq,
        booking_passenger_id=booking_passenger_id,
        booking_id=booking_id,
        ticket_id=ticket_id,
        event_type=event_type,
        previous_status=previous_status,
        new_status=new_status,
        event_timestamp=datetime.now(timezone.utc),
        actor_type=actor_type,
        actor_id=actor_id,
        reason=reason,
        metadata_json=metadata or {},
        idempotency_key=idempotency_key,
    )
    db.add(ev)
    return ev


def append_seat_event(
    db: Session,
    *,
    trip_id: str,
    trip_seat_id: str,
    booking_id: UUID | None,
    booking_passenger_id: UUID | None,
    event_type: str,
    previous_status: str | None,
    new_status: str,
    actor_type: str,
    actor_id: str | None = None,
    reason: str | None = None,
    metadata: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> SeatAllocationHistory:
    seq = _alloc_seq(db, "seat_allocation_history")
    ev = SeatAllocationHistory(
        ingestion_seq=seq,
        trip_id=trip_id,
        trip_seat_id=trip_seat_id,
        booking_id=booking_id,
        booking_passenger_id=booking_passenger_id,
        event_type=event_type,
        previous_status=previous_status,
        new_status=new_status,
        event_timestamp=datetime.now(timezone.utc),
        actor_type=actor_type,
        actor_id=actor_id,
        reason=reason,
        metadata_json=metadata or {},
        idempotency_key=idempotency_key,
    )
    db.add(ev)
    return ev


def append_payment_event(
    db: Session,
    *,
    payment_transaction_id: UUID,
    booking_id: UUID,
    event_type: str,
    previous_status: str | None,
    new_status: str,
    amount: Decimal | None,
    actor_type: str,
    actor_id: str | None = None,
    reason: str | None = None,
    metadata: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> PaymentEventHistory:
    seq = _alloc_seq(db, "payment_event_history")
    ev = PaymentEventHistory(
        ingestion_seq=seq,
        payment_transaction_id=payment_transaction_id,
        booking_id=booking_id,
        event_type=event_type,
        previous_status=previous_status,
        new_status=new_status,
        amount=amount,
        currency="INR",
        event_timestamp=datetime.now(timezone.utc),
        actor_type=actor_type,
        actor_id=actor_id,
        reason=reason,
        metadata_json=metadata or {},
        idempotency_key=idempotency_key,
    )
    db.add(ev)
    return ev


def append_refund_event(
    db: Session,
    *,
    refund_request_id: UUID,
    booking_id: UUID,
    booking_passenger_id: UUID | None,
    event_type: str,
    previous_status: str | None,
    new_status: str,
    amount: Decimal | None,
    actor_type: str,
    actor_id: str | None = None,
    reason: str | None = None,
    metadata: dict[str, Any] | None = None,
    idempotency_key: str | None = None,
) -> RefundEventHistory:
    seq = _alloc_seq(db, "refund_event_history")
    ev = RefundEventHistory(
        ingestion_seq=seq,
        refund_request_id=refund_request_id,
        booking_id=booking_id,
        booking_passenger_id=booking_passenger_id,
        event_type=event_type,
        previous_status=previous_status,
        new_status=new_status,
        amount=amount,
        currency="INR",
        event_timestamp=datetime.now(timezone.utc),
        actor_type=actor_type,
        actor_id=actor_id,
        reason=reason,
        metadata_json=metadata or {},
        idempotency_key=idempotency_key,
    )
    db.add(ev)
    return ev


def append_outbox_event(
    db: Session,
    *,
    aggregate_type: str,
    aggregate_id: str,
    event_type: str,
    payload: dict[str, Any],
    idempotency_key: str | None = None,
) -> OutboxEvent:
    ev = OutboxEvent(
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        event_type=event_type,
        payload_json=payload,
        idempotency_key=idempotency_key,
        status="PENDING",
    )
    db.add(ev)
    return ev
