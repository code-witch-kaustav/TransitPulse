"""SQLAlchemy 2.x ORM models mapped strictly to Neon schema `raw`.

No DDL creation runs on FastAPI startup; `Bus-DE/data_project_setup/ddl/` is canonical.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CHAR,
    Date,
    DateTime,
    Integer,
    Numeric,
    SmallInteger,
    Text,
    BigInteger,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


RAW_ARGS = {"schema": "raw"}


class User(Base):
    __tablename__ = "users"
    __table_args__ = RAW_ARGS

    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    phone: Mapped[str | None] = mapped_column(Text)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False, default="passenger")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class Passenger(Base):
    __tablename__ = "passengers"
    __table_args__ = RAW_ARGS

    passenger_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    owner_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    full_name: Mapped[str] = mapped_column(Text, nullable=False)
    age: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    gender: Mapped[str | None] = mapped_column(Text)
    phone: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str | None] = mapped_column(Text)
    id_type: Mapped[str | None] = mapped_column(Text)
    id_reference_masked: Mapped[str | None] = mapped_column(Text)
    is_saved_profile: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class City(Base):
    __tablename__ = "cities"
    __table_args__ = RAW_ARGS

    city_id: Mapped[str] = mapped_column(Text, primary_key=True)
    city_name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    state: Mapped[str] = mapped_column(Text, nullable=False)
    is_hub: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Stop(Base):
    __tablename__ = "stops"
    __table_args__ = RAW_ARGS

    stop_id: Mapped[str] = mapped_column(Text, primary_key=True)
    city_id: Mapped[str] = mapped_column(Text, nullable=False)
    stop_name: Mapped[str] = mapped_column(Text, nullable=False)
    landmark: Mapped[str | None] = mapped_column(Text)
    stop_type: Mapped[str] = mapped_column(Text, nullable=False)
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(9, 6))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Operator(Base):
    __tablename__ = "operators"
    __table_args__ = RAW_ARGS

    operator_id: Mapped[str] = mapped_column(Text, primary_key=True)
    operator_code: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    operator_name: Mapped[str] = mapped_column(Text, nullable=False)
    contact_email: Mapped[str | None] = mapped_column(Text)
    contact_phone: Mapped[str | None] = mapped_column(Text)
    rating: Mapped[Decimal] = mapped_column(Numeric(2, 1), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Route(Base):
    __tablename__ = "routes"
    __table_args__ = RAW_ARGS

    route_id: Mapped[str] = mapped_column(Text, primary_key=True)
    route_code: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    source_city_id: Mapped[str] = mapped_column(Text, nullable=False)
    destination_city_id: Mapped[str] = mapped_column(Text, nullable=False)
    source_stop_id: Mapped[str] = mapped_column(Text, nullable=False)
    destination_stop_id: Mapped[str] = mapped_column(Text, nullable=False)
    distance_km: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    estimated_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Bus(Base):
    __tablename__ = "buses"
    __table_args__ = RAW_ARGS

    bus_id: Mapped[str] = mapped_column(Text, primary_key=True)
    operator_id: Mapped[str] = mapped_column(Text, nullable=False)
    registration_ref: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    bus_name: Mapped[str] = mapped_column(Text, nullable=False)
    bus_type: Mapped[str] = mapped_column(Text, nullable=False)
    layout_template: Mapped[str] = mapped_column(Text, nullable=False)
    total_seats: Mapped[int] = mapped_column(Integer, nullable=False)
    has_upper_deck: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    amenities: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Trip(Base):
    __tablename__ = "trips"
    __table_args__ = RAW_ARGS

    trip_id: Mapped[str] = mapped_column(Text, primary_key=True)
    route_id: Mapped[str] = mapped_column(Text, nullable=False)
    bus_id: Mapped[str] = mapped_column(Text, nullable=False)
    operator_id: Mapped[str] = mapped_column(Text, nullable=False)
    journey_date: Mapped[date] = mapped_column(Date, nullable=False)
    departure_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    arrival_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    base_fare: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    trip_status: Mapped[str] = mapped_column(Text, nullable=False, default="SCHEDULED")
    boarding_points: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    dropping_points: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TripSeat(Base):
    __tablename__ = "trip_seats"
    __table_args__ = RAW_ARGS

    trip_seat_id: Mapped[str] = mapped_column(Text, primary_key=True)
    trip_id: Mapped[str] = mapped_column(Text, nullable=False)
    seat_label: Mapped[str] = mapped_column(Text, nullable=False)
    seat_type: Mapped[str] = mapped_column(Text, nullable=False)
    deck: Mapped[str] = mapped_column(Text, nullable=False)
    row_num: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    col_num: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    is_window: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_aisle: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_ladies_reserved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    fare_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    seat_status: Mapped[str] = mapped_column(Text, nullable=False, default="AVAILABLE")
    held_by_hold_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    held_by_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    hold_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SeatHold(Base):
    __tablename__ = "seat_holds"
    __table_args__ = RAW_ARGS

    hold_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    trip_id: Mapped[str] = mapped_column(Text, nullable=False)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    seat_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="ACTIVE")
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = RAW_ARGS

    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    booking_reference: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    trip_id: Mapped[str] = mapped_column(Text, nullable=False)
    boarding_stop_id: Mapped[str | None] = mapped_column(Text)
    dropping_stop_id: Mapped[str | None] = mapped_column(Text)
    boarding_point_name: Mapped[str | None] = mapped_column(Text)
    dropping_point_name: Mapped[str | None] = mapped_column(Text)
    hold_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    booking_status: Mapped[str] = mapped_column(Text, nullable=False, default="PENDING_PAYMENT")
    passenger_count: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    net_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    refunded_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    contact_email: Mapped[str] = mapped_column(Text, nullable=False)
    contact_phone: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class BookingPassenger(Base):
    __tablename__ = "booking_passengers"
    __table_args__ = RAW_ARGS

    booking_passenger_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    ticket_id: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    passenger_profile_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    trip_seat_id: Mapped[str] = mapped_column(Text, nullable=False)
    seat_label: Mapped[str] = mapped_column(Text, nullable=False)
    passenger_name: Mapped[str] = mapped_column(Text, nullable=False)
    passenger_age: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    passenger_gender: Mapped[str | None] = mapped_column(Text)
    contact_phone: Mapped[str | None] = mapped_column(Text)
    fare_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    passenger_status: Mapped[str] = mapped_column(Text, nullable=False, default="PENDING_PAYMENT")
    qr_token_hash: Mapped[str | None] = mapped_column(Text, unique=True)
    qr_token_nonce: Mapped[str | None] = mapped_column(Text)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class BookingSeat(Base):
    __tablename__ = "booking_seats"
    __table_args__ = RAW_ARGS

    booking_seat_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_passenger_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    trip_id: Mapped[str] = mapped_column(Text, nullable=False)
    trip_seat_id: Mapped[str] = mapped_column(Text, nullable=False)
    seat_label: Mapped[str] = mapped_column(Text, nullable=False)
    allocation_status: Mapped[str] = mapped_column(Text, nullable=False, default="HELD")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allocated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    released_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class TicketDocument(Base):
    __tablename__ = "ticket_documents"
    __table_args__ = RAW_ARGS

    document_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_passenger_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    document_type: Mapped[str] = mapped_column(Text, nullable=False)
    document_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    storage_key: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="ACTIVE")
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class RefundPolicy(Base):
    __tablename__ = "refund_policies"
    __table_args__ = RAW_ARGS

    policy_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    policy_code: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    policy_name: Mapped[str] = mapped_column(Text, nullable=False)
    min_hours_before_departure: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)
    max_hours_before_departure: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    refund_percent: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    is_provisional: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"
    __table_args__ = RAW_ARGS

    payment_transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    payment_reference: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    refunded_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    payment_method: Mapped[str | None] = mapped_column(Text)
    payment_status: Mapped[str] = mapped_column(Text, nullable=False, default="CREATED")
    simulator_provider: Mapped[str] = mapped_column(Text, nullable=False, default="BUSPAY_TEST_SIMULATOR")
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    checkout_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class PaymentAttempt(Base):
    __tablename__ = "payment_attempts"
    __table_args__ = RAW_ARGS

    payment_attempt_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    payment_transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    payment_method: Mapped[str] = mapped_column(Text, nullable=False)
    test_instrument_ref: Mapped[str | None] = mapped_column(Text)
    simulated_scenario: Mapped[str] = mapped_column(Text, nullable=False)
    attempt_status: Mapped[str] = mapped_column(Text, nullable=False, default="INITIATED")
    gateway_response_code: Mapped[str | None] = mapped_column(Text)
    gateway_message: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class RefundRequest(Base):
    __tablename__ = "refund_requests"
    __table_args__ = RAW_ARGS

    refund_request_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    refund_reference: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_passenger_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    payment_transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    requested_by_user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    policy_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    eligible_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    refund_percent_applied: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    policy_explanation: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    refund_status: Mapped[str] = mapped_column(Text, nullable=False, default="PENDING_APPROVAL")
    reviewed_by_user_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    merchant_decision_reason: Mapped[str | None] = mapped_column(Text)
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class RefundTransaction(Base):
    __tablename__ = "refund_transactions"
    __table_args__ = RAW_ARGS

    refund_transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    refund_request_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    payment_transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    simulator_refund_ref: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    refund_tx_status: Mapped[str] = mapped_column(Text, nullable=False, default="PROCESSING")
    gateway_message: Mapped[str | None] = mapped_column(Text)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = RAW_ARGS

    notification_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    user_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    audience_role: Mapped[str] = mapped_column(Text, nullable=False)
    notification_type: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    related_entity_type: Mapped[str | None] = mapped_column(Text)
    related_entity_id: Mapped[str | None] = mapped_column(Text)
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class WebhookDeliveryLog(Base):
    __tablename__ = "webhook_delivery_logs"
    __table_args__ = RAW_ARGS

    webhook_log_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    idempotency_key: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    payment_transaction_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    signature_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    processing_status: Mapped[str] = mapped_column(Text, nullable=False)
    http_status: Mapped[int] = mapped_column(Integer, nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class OutboxEvent(Base):
    __tablename__ = "outbox_events"
    __table_args__ = RAW_ARGS

    outbox_event_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    aggregate_type: Mapped[str] = mapped_column(Text, nullable=False)
    aggregate_id: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="PENDING")
    attempt_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class BookingEventHistory(Base):
    __tablename__ = "booking_event_history"
    __table_args__ = RAW_ARGS

    event_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    ingestion_seq: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_reference: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(Text)
    new_status: Mapped[str] = mapped_column(Text, nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    actor_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class PassengerEventHistory(Base):
    __tablename__ = "passenger_event_history"
    __table_args__ = RAW_ARGS

    event_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    ingestion_seq: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    booking_passenger_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    ticket_id: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(Text)
    new_status: Mapped[str] = mapped_column(Text, nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    actor_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class SeatAllocationHistory(Base):
    __tablename__ = "seat_allocation_history"
    __table_args__ = RAW_ARGS

    event_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    ingestion_seq: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    trip_id: Mapped[str] = mapped_column(Text, nullable=False)
    trip_seat_id: Mapped[str] = mapped_column(Text, nullable=False)
    booking_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    booking_passenger_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(Text)
    new_status: Mapped[str] = mapped_column(Text, nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    actor_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class PaymentEventHistory(Base):
    __tablename__ = "payment_event_history"
    __table_args__ = RAW_ARGS

    event_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    ingestion_seq: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    payment_transaction_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(Text)
    new_status: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    actor_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))


class RefundEventHistory(Base):
    __tablename__ = "refund_event_history"
    __table_args__ = RAW_ARGS

    event_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    ingestion_seq: Mapped[int] = mapped_column(BigInteger, unique=True, nullable=False)
    refund_request_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    booking_passenger_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(Text)
    new_status: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    currency: Mapped[str] = mapped_column(CHAR(3), nullable=False, default="INR")
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
    actor_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(Text)
    reason: Mapped[str | None] = mapped_column(Text)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    idempotency_key: Mapped[str | None] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=text("now()"))
