"""Merchant dashboard KPI metrics, transaction search, refund queue, and webhook log services."""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models import (
    Booking,
    BookingPassenger,
    PaymentAttempt,
    PaymentTransaction,
    RefundRequest,
    WebhookDeliveryLog,
)
from app.schemas.booking import (
    MerchantMetricsOut,
    PaymentAttemptOut,
    PaymentOut,
    RefundRequestOut,
    WebhookLogOut,
)
from app.services.refund_service import _to_refund_out


def get_merchant_metrics(db: Session) -> MerchantMetricsOut:
    total = int(db.scalar(select(func.count(PaymentTransaction.payment_transaction_id))) or 0)
    success = int(
        db.scalar(
            select(func.count(PaymentTransaction.payment_transaction_id)).where(
                PaymentTransaction.payment_status.in_(["SUCCESS", "PARTIALLY_REFUNDED", "REFUNDED"])
            )
        )
        or 0
    )
    failed = int(
        db.scalar(
            select(func.count(PaymentTransaction.payment_transaction_id)).where(
                PaymentTransaction.payment_status.in_(["FAILED", "DECLINED", "EXPIRED"])
            )
        )
        or 0
    )
    pending = int(
        db.scalar(
            select(func.count(PaymentTransaction.payment_transaction_id)).where(
                PaymentTransaction.payment_status.in_(["CREATED", "PENDING"])
            )
        )
        or 0
    )
    refunded_tx = int(
        db.scalar(
            select(func.count(PaymentTransaction.payment_transaction_id)).where(
                PaymentTransaction.payment_status.in_(["PARTIALLY_REFUNDED", "REFUNDED"])
            )
        )
        or 0
    )
    pending_approvals = int(
        db.scalar(
            select(func.count(RefundRequest.refund_request_id)).where(
                RefundRequest.refund_status == "PENDING_APPROVAL"
            )
        )
        or 0
    )
    gross = db.scalar(
        select(func.coalesce(func.sum(PaymentTransaction.amount), 0)).where(
            PaymentTransaction.payment_status.in_(["SUCCESS", "PARTIALLY_REFUNDED", "REFUNDED"])
        )
    ) or Decimal("0.00")
    refunded_amt = db.scalar(
        select(func.coalesce(func.sum(PaymentTransaction.refunded_amount), 0))
    ) or Decimal("0.00")

    gross_d = Decimal(str(gross))
    ref_d = Decimal(str(refunded_amt))
    return MerchantMetricsOut(
        total_transactions=total,
        successful_transactions=success,
        failed_transactions=failed,
        pending_transactions=pending,
        refunded_transactions=refunded_tx,
        pending_refund_approvals=pending_approvals,
        gross_simulated_amount=gross_d,
        refunded_amount=ref_d,
        net_simulated_amount=gross_d - ref_d,
    )


def list_merchant_transactions(
    db: Session, *, status: str | None = None, search: str | None = None, limit: int = 100
) -> list[PaymentOut]:
    stmt = select(PaymentTransaction, Booking).join(
        Booking, Booking.booking_id == PaymentTransaction.booking_id
    )
    if status:
        stmt = stmt.where(PaymentTransaction.payment_status == status)
    if search:
        term = f"%{search.strip()}%"
        ticket_subq = (
            select(BookingPassenger.booking_id)
            .where(BookingPassenger.ticket_id.ilike(term))
        )
        stmt = stmt.where(
            or_(
                PaymentTransaction.payment_reference.ilike(term),
                Booking.booking_reference.ilike(term),
                Booking.booking_id.in_(ticket_subq),
            )
        )
    rows = db.execute(stmt.order_by(PaymentTransaction.updated_at.desc()).limit(limit)).all()
    out: list[PaymentOut] = []
    for pt, booking in rows:
        attempts = list(
            db.scalars(
                select(PaymentAttempt)
                .where(PaymentAttempt.payment_transaction_id == pt.payment_transaction_id)
                .order_by(PaymentAttempt.attempt_number.asc())
            ).all()
        )
        out.append(
            PaymentOut(
                payment_transaction_id=str(pt.payment_transaction_id),
                payment_reference=pt.payment_reference,
                booking_id=str(pt.booking_id),
                booking_reference=booking.booking_reference,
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
        )
    return out


def list_merchant_refund_queue(
    db: Session, *, status: str | None = None, limit: int = 100
) -> list[RefundRequestOut]:
    stmt = select(RefundRequest)
    if status:
        stmt = stmt.where(RefundRequest.refund_status == status)
    rows = list(db.scalars(stmt.order_by(RefundRequest.requested_at.desc()).limit(limit)).all())
    return [_to_refund_out(db, r) for r in rows]


def list_webhook_logs(db: Session, limit: int = 100) -> list[WebhookLogOut]:
    rows = list(
        db.scalars(
            select(WebhookDeliveryLog)
            .order_by(WebhookDeliveryLog.received_at.desc())
            .limit(limit)
        ).all()
    )
    return [
        WebhookLogOut(
            webhook_log_id=str(w.webhook_log_id),
            idempotency_key=w.idempotency_key,
            event_type=w.event_type,
            payment_transaction_id=str(w.payment_transaction_id) if w.payment_transaction_id else None,
            signature_valid=w.signature_valid,
            processing_status=w.processing_status,
            http_status=w.http_status,
            payload_json=w.payload_json,
            error_message=w.error_message,
            received_at=w.received_at,
        )
        for w in rows
    ]


def get_merchant_refund_detail(db: Session, refund_request_id: UUID) -> RefundRequestOut | None:
    rr = db.get(RefundRequest, refund_request_id)
    return _to_refund_out(db, rr) if rr else None
