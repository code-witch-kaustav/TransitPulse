"""Booking, family/group passenger, ticket, payment, refund, and merchant schemas."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class PassengerInput(BaseModel):
    trip_seat_id: str
    passenger_name: str = Field(min_length=2, max_length=120)
    passenger_age: int = Field(ge=1, le=120)
    passenger_gender: str | None = Field(default=None, max_length=16)
    contact_phone: str | None = Field(default=None, max_length=20)
    passenger_profile_id: str | None = None


class CreateBookingRequest(BaseModel):
    trip_id: str
    hold_id: str
    boarding_stop_id: str | None = None
    dropping_stop_id: str | None = None
    boarding_point_name: str | None = None
    dropping_point_name: str | None = None
    contact_email: EmailStr
    contact_phone: str | None = Field(default=None, max_length=20)
    passengers: list[PassengerInput] = Field(min_length=1, max_length=10)
    idempotency_key: str | None = Field(default=None, max_length=128)


class BookingPassengerOut(BaseModel):
    booking_passenger_id: str
    ticket_id: str
    trip_seat_id: str
    seat_label: str
    passenger_name: str
    passenger_age: int
    passenger_gender: str | None
    contact_phone: str | None
    fare_amount: Decimal
    currency: str
    passenger_status: str
    cancelled_at: datetime | None = None


class BookingEventOut(BaseModel):
    event_id: str
    ingestion_seq: int
    event_type: str
    previous_status: str | None
    new_status: str
    event_timestamp: datetime
    actor_type: str
    reason: str | None


class BookingDetailOut(BaseModel):
    booking_id: str
    booking_reference: str  # Public Booking ID
    trip_id: str
    route_label: str
    source_city_name: str
    destination_city_name: str
    operator_name: str
    bus_name: str
    bus_type: str
    departure_time: datetime
    arrival_time: datetime
    boarding_point_name: str | None
    dropping_point_name: str | None
    booking_status: str
    passenger_count: int
    gross_amount: Decimal
    discount_amount: Decimal
    net_amount: Decimal
    refunded_amount: Decimal
    currency: str
    contact_email: str
    contact_phone: str | None
    confirmed_at: datetime | None
    cancelled_at: datetime | None
    created_at: datetime
    updated_at: datetime
    payment_transaction_id: str | None = None
    payment_reference: str | None = None
    payment_status: str | None = None
    passengers: list[BookingPassengerOut]
    event_history: list[BookingEventOut] = []


class ReactivateBookingRequest(BaseModel):
    reason: str = Field(
        default="Controlled reactivation acceptance test (CONFIRMED -> CANCELLED -> CONFIRMED)",
        max_length=300,
    )


class CreatePaymentRequest(BaseModel):
    booking_id: str
    idempotency_key: str | None = Field(default=None, max_length=128)


class SimulatePaymentRequest(BaseModel):
    payment_method: str = Field(pattern="^(UPI_TEST|WALLET_TEST|CARD_TOKEN_TEST)$")
    test_instrument_ref: str = Field(min_length=2, max_length=80)
    simulated_scenario: str = Field(pattern="^(SUCCESS|FAILED|PENDING|DECLINED|EXPIRED)$")
    idempotency_key: str | None = Field(default=None, max_length=128)


class PaymentAttemptOut(BaseModel):
    payment_attempt_id: str
    attempt_number: int
    payment_method: str
    test_instrument_ref: str | None
    simulated_scenario: str
    attempt_status: str
    gateway_response_code: str | None
    gateway_message: str | None
    attempted_at: datetime
    completed_at: datetime | None


class PaymentOut(BaseModel):
    payment_transaction_id: str
    payment_reference: str
    booking_id: str
    booking_reference: str
    amount: Decimal
    refunded_amount: Decimal
    currency: str
    payment_method: str | None
    payment_status: str
    simulator_provider: str
    checkout_expires_at: datetime
    paid_at: datetime | None
    created_at: datetime
    updated_at: datetime
    attempts: list[PaymentAttemptOut] = []


class PaymentWebhookPayload(BaseModel):
    idempotency_key: str = Field(min_length=4, max_length=128)
    event_type: str
    payment_reference: str
    booking_reference: str
    amount: Decimal
    currency: str = "INR"
    result_status: str = Field(pattern="^(SUCCESS|FAILED|PENDING|DECLINED|EXPIRED)$")
    payment_method: str | None = None
    gateway_message: str | None = None


class RefundEligibilityOut(BaseModel):
    booking_id: str
    booking_reference: str
    booking_passenger_id: str
    ticket_id: str
    passenger_name: str
    seat_label: str
    fare_amount: Decimal
    eligible: bool
    reason: str
    hours_before_departure: Decimal
    refund_percent: Decimal
    eligible_amount: Decimal
    currency: str = "INR"
    policy_code: str | None
    policy_explanation: str
    is_provisional: bool


class CreateRefundRequestBody(BaseModel):
    booking_id: str
    booking_passenger_id: str
    reason: str = Field(min_length=3, max_length=400)
    confirm_cancellation: bool = True
    idempotency_key: str | None = Field(default=None, max_length=128)


class MerchantRefundDecisionBody(BaseModel):
    decision: str = Field(pattern="^(APPROVE|REJECT)$")
    reason: str = Field(min_length=3, max_length=400)
    simulate_failure: bool = False


class RefundRequestOut(BaseModel):
    refund_request_id: str
    refund_reference: str
    booking_id: str
    booking_reference: str
    booking_passenger_id: str | None
    ticket_id: str | None
    passenger_name: str | None
    payment_transaction_id: str
    payment_reference: str | None
    requested_amount: Decimal
    eligible_amount: Decimal
    currency: str
    refund_percent_applied: Decimal
    policy_explanation: str
    reason: str
    refund_status: str
    merchant_decision_reason: str | None
    requested_at: datetime
    reviewed_at: datetime | None


class TicketValidationOut(BaseModel):
    valid: bool
    ticket_id: str | None
    booking_reference: str | None
    passenger_status: str | None
    booking_status: str | None
    message: str


class MerchantMetricsOut(BaseModel):
    total_transactions: int
    successful_transactions: int
    failed_transactions: int
    pending_transactions: int
    refunded_transactions: int
    pending_refund_approvals: int
    gross_simulated_amount: Decimal
    refunded_amount: Decimal
    net_simulated_amount: Decimal
    currency: str = "INR"


class WebhookLogOut(BaseModel):
    webhook_log_id: str
    idempotency_key: str
    event_type: str
    payment_transaction_id: str | None
    signature_valid: bool
    processing_status: str
    http_status: int
    payload_json: dict[str, Any]
    error_message: str | None
    received_at: datetime


class NotificationOut(BaseModel):
    notification_id: str
    audience_role: str
    notification_type: str
    title: str
    message: str
    related_entity_type: str | None
    related_entity_id: str | None
    is_read: bool
    created_at: datetime
