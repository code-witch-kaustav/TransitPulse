"""Unit tests for provisional refund policy engine, ID generators, and parent status aggregation."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from app.domain.aggregation import aggregate_booking_status
from app.domain.ids import new_booking_reference, new_ticket_id
from app.domain.policy import PolicyTier, evaluate_refund_eligibility

TIERS = [
    PolicyTier("p1", "PROV_24H_PLUS", "Provisional >= 24h", Decimal("24"), None, Decimal("90"), True),
    PolicyTier("p2", "PROV_6H_TO_24H", "Provisional 6-24h", Decimal("6"), Decimal("24"), Decimal("50"), True),
    PolicyTier("p3", "PROV_2H_TO_6H", "Provisional 2-6h", Decimal("2"), Decimal("6"), Decimal("25"), True),
    PolicyTier("p4", "PROV_UNDER_2H", "Provisional < 2h", Decimal("0"), Decimal("2"), Decimal("0"), True),
]


def test_public_id_formats():
    bk = new_booking_reference()
    tk1 = new_ticket_id(bk, 1)
    tk2 = new_ticket_id(bk, 2)
    assert bk.startswith("BK-")
    assert tk1.startswith("TK-") and tk1.endswith("-01")
    assert tk2.endswith("-02")
    assert bk.removeprefix("BK-") in tk1


def test_parent_booking_status_aggregation():
    assert aggregate_booking_status(["CONFIRMED", "CONFIRMED", "CONFIRMED"], "PENDING_PAYMENT") == "CONFIRMED"
    assert aggregate_booking_status(["CANCELLED", "CONFIRMED", "CONFIRMED"], "CONFIRMED") == "PARTIALLY_CANCELLED"
    assert aggregate_booking_status(["CANCELLED", "CANCELLED"], "PARTIALLY_CANCELLED") == "CANCELLED"
    assert aggregate_booking_status(["PENDING_PAYMENT", "PENDING_PAYMENT"], "PENDING_PAYMENT") == "PENDING_PAYMENT"


def test_refund_policy_tiers_and_provisional_flag():
    now = datetime(2026, 12, 27, 10, 0, tzinfo=timezone.utc)
    # 30 hours out -> 90%
    r1 = evaluate_refund_eligibility(
        passenger_status="CONFIRMED",
        payment_status="SUCCESS",
        passenger_fare=Decimal("500.00"),
        departure_time=now + timedelta(hours=30),
        policy_tiers=TIERS,
        now=now,
    )
    assert r1.eligible is True
    assert r1.refund_percent == Decimal("90")
    assert r1.eligible_amount == Decimal("450.00")
    assert r1.is_provisional is True
    assert "PROVISIONAL" in r1.policy_explanation

    # 12 hours out -> 50%
    r2 = evaluate_refund_eligibility(
        passenger_status="CONFIRMED",
        payment_status="SUCCESS",
        passenger_fare=Decimal("500.00"),
        departure_time=now + timedelta(hours=12),
        policy_tiers=TIERS,
        now=now,
    )
    assert r2.eligible is True
    assert r2.eligible_amount == Decimal("250.00")

    # 1 hour out -> ineligible
    r3 = evaluate_refund_eligibility(
        passenger_status="CONFIRMED",
        payment_status="SUCCESS",
        passenger_fare=Decimal("500.00"),
        departure_time=now + timedelta(hours=1),
        policy_tiers=TIERS,
        now=now,
    )
    assert r3.eligible is False
    assert r3.eligible_amount == Decimal("0.00")

    # Unpaid or already cancelled -> ineligible
    r4 = evaluate_refund_eligibility(
        passenger_status="CANCELLED",
        payment_status="SUCCESS",
        passenger_fare=Decimal("500.00"),
        departure_time=now + timedelta(hours=48),
        policy_tiers=TIERS,
        now=now,
    )
    assert r4.eligible is False
    r5 = evaluate_refund_eligibility(
        passenger_status="CONFIRMED",
        payment_status="PENDING",
        passenger_fare=Decimal("500.00"),
        departure_time=now + timedelta(hours=48),
        policy_tiers=TIERS,
        now=now,
    )
    assert r5.eligible is False
