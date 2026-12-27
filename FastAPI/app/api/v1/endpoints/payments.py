"""BusPay TEST SIMULATOR payment, webhook, cancellation, refund, merchant, and notification endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_idempotency_key, require_merchant
from app.db.models import User
from app.db.session import get_db
from app.schemas.booking import (
    CreatePaymentRequest,
    CreateRefundRequestBody,
    MerchantMetricsOut,
    MerchantRefundDecisionBody,
    NotificationOut,
    PaymentOut,
    PaymentWebhookPayload,
    RefundEligibilityOut,
    RefundRequestOut,
    SimulatePaymentRequest,
    WebhookLogOut,
)
from app.services import merchant_service, notification_service, payment_service, refund_service

router = APIRouter(tags=["payments-refunds-merchant"])


# --- Payments (BusPay TEST SIMULATOR) ---
@router.post("/payments/create", response_model=PaymentOut, status_code=201)
def create_payment(
    body: CreatePaymentRequest,
    user: User = Depends(get_current_user),
    idem_header: str | None = Depends(get_idempotency_key),
    db: Session = Depends(get_db),
):
    if not body.idempotency_key and idem_header:
        body.idempotency_key = idem_header
    return payment_service.create_payment_session(db, user, body)


@router.get("/payments/{payment_id}", response_model=PaymentOut)
def get_payment(
    payment_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return payment_service.get_payment(db, payment_id, user)


@router.post("/payments/{payment_id}/simulate", response_model=PaymentOut)
def simulate_payment(
    payment_id: UUID,
    body: SimulatePaymentRequest,
    user: User = Depends(get_current_user),
    idem_header: str | None = Depends(get_idempotency_key),
    db: Session = Depends(get_db),
):
    if not body.idempotency_key and idem_header:
        body.idempotency_key = idem_header
    return payment_service.simulate_payment_attempt(db, user, payment_id, body)


@router.post("/webhooks/payment")
async def payment_webhook(
    request: Request,
    x_buspay_signature: str | None = Header(default=None, alias="X-BusPay-Signature"),
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    payload = PaymentWebhookPayload.model_validate_json(raw_body)
    return payment_service.process_payment_webhook(
        db, raw_body=raw_body, signature_header=x_buspay_signature, payload=payload
    )


# --- Cancellations & Refunds ---
@router.get("/cancellations/eligibility", response_model=RefundEligibilityOut)
def refund_eligibility(
    booking_id: UUID = Query(...),
    booking_passenger_id: UUID = Query(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return refund_service.check_passenger_refund_eligibility(
        db, booking_id=booking_id, booking_passenger_id=booking_passenger_id, user=user
    )


@router.post("/refunds/requests", response_model=RefundRequestOut, status_code=201)
def create_refund_request(
    body: CreateRefundRequestBody,
    user: User = Depends(get_current_user),
    idem_header: str | None = Depends(get_idempotency_key),
    db: Session = Depends(get_db),
):
    if not body.idempotency_key and idem_header:
        body.idempotency_key = idem_header
    return refund_service.create_passenger_cancellation_refund_request(db, user, body)


@router.get("/refunds/requests", response_model=list[RefundRequestOut])
def my_refund_requests(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return refund_service.list_user_refund_requests(db, user)


# --- Merchant Dashboard (RBAC: merchant / admin only) ---
@router.get("/merchant/metrics", response_model=MerchantMetricsOut)
def merchant_metrics(
    _merchant: User = Depends(require_merchant),
    db: Session = Depends(get_db),
):
    return merchant_service.get_merchant_metrics(db)


@router.get("/merchant/transactions", response_model=list[PaymentOut])
def merchant_transactions(
    status: str | None = None,
    search: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    _merchant: User = Depends(require_merchant),
    db: Session = Depends(get_db),
):
    return merchant_service.list_merchant_transactions(db, status=status, search=search, limit=limit)


@router.get("/merchant/refunds", response_model=list[RefundRequestOut])
def merchant_refunds(
    status: str | None = None,
    limit: int = Query(default=100, ge=1, le=500),
    _merchant: User = Depends(require_merchant),
    db: Session = Depends(get_db),
):
    return merchant_service.list_merchant_refund_queue(db, status=status, limit=limit)


@router.post("/merchant/refunds/{refund_request_id}/decision", response_model=RefundRequestOut)
def merchant_refund_decision(
    refund_request_id: UUID,
    body: MerchantRefundDecisionBody,
    merchant: User = Depends(require_merchant),
    db: Session = Depends(get_db),
):
    return refund_service.merchant_decide_refund(db, merchant, refund_request_id, body)


@router.get("/merchant/webhooks", response_model=list[WebhookLogOut])
def merchant_webhooks(
    limit: int = Query(default=100, ge=1, le=500),
    _merchant: User = Depends(require_merchant),
    db: Session = Depends(get_db),
):
    return merchant_service.list_webhook_logs(db, limit=limit)


# --- Notifications ---
@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return [
        NotificationOut(
            notification_id=str(n.notification_id),
            audience_role=n.audience_role,
            notification_type=n.notification_type,
            title=n.title,
            message=n.message,
            related_entity_type=n.related_entity_type,
            related_entity_id=n.related_entity_id,
            is_read=n.is_read,
            created_at=n.created_at,
        )
        for n in notification_service.list_user_notifications(db, user)
    ]


@router.post("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_read(
    notification_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = notification_service.mark_notification_read(db, user, notification_id)
    return NotificationOut(
        notification_id=str(n.notification_id),
        audience_role=n.audience_role,
        notification_type=n.notification_type,
        title=n.title,
        message=n.message,
        related_entity_type=n.related_entity_type,
        related_entity_id=n.related_entity_id,
        is_read=n.is_read,
        created_at=n.created_at,
    )
