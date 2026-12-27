"""Configurable, PROVISIONAL cancellation & refund policy engine.

All calculations run exclusively on the FastAPI backend.
The default tiers are marked PROVISIONAL pending business-owner confirmation.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class PolicyTier:
    policy_id: str | None
    policy_code: str
    policy_name: str
    min_hours_before_departure: Decimal
    max_hours_before_departure: Decimal | None
    refund_percent: Decimal
    is_provisional: bool


@dataclass(frozen=True)
class RefundEligibilityResult:
    eligible: bool
    reason: str
    hours_before_departure: Decimal
    refund_percent: Decimal
    eligible_amount: Decimal
    policy_id: str | None
    policy_code: str | None
    policy_explanation: str
    is_provisional: bool


def evaluate_refund_eligibility(
    *,
    passenger_status: str,
    payment_status: str,
    passenger_fare: Decimal,
    departure_time: datetime,
    policy_tiers: list[PolicyTier],
    now: datetime | None = None,
) -> RefundEligibilityResult:
    eval_time = now or datetime.now(timezone.utc)
    if departure_time.tzinfo is None:
        departure_time = departure_time.replace(tzinfo=timezone.utc)

    delta_hours = Decimal(str((departure_time - eval_time).total_seconds() / 3600)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    if passenger_status != "CONFIRMED":
        return RefundEligibilityResult(
            eligible=False,
            reason=f"Ticket status is {passenger_status}; only CONFIRMED tickets can be cancelled for a refund.",
            hours_before_departure=delta_hours,
            refund_percent=Decimal("0.00"),
            eligible_amount=Decimal("0.00"),
            policy_id=None,
            policy_code=None,
            policy_explanation="Ticket is not in CONFIRMED status.",
            is_provisional=True,
        )

    if payment_status not in {"SUCCESS", "PARTIALLY_REFUNDED"}:
        return RefundEligibilityResult(
            eligible=False,
            reason=f"Payment status is {payment_status}; refunds require a verified SUCCESS payment.",
            hours_before_departure=delta_hours,
            refund_percent=Decimal("0.00"),
            eligible_amount=Decimal("0.00"),
            policy_id=None,
            policy_code=None,
            policy_explanation="No verified completed payment for this ticket.",
            is_provisional=True,
        )

    if delta_hours <= Decimal("0"):
        return RefundEligibilityResult(
            eligible=False,
            reason="Trip has already departed; cancellation and refund are no longer eligible.",
            hours_before_departure=delta_hours,
            refund_percent=Decimal("0.00"),
            eligible_amount=Decimal("0.00"),
            policy_id=None,
            policy_code="PAST_DEPARTURE",
            policy_explanation="Departure window has passed.",
            is_provisional=True,
        )

    # Sort highest minimum window first
    sorted_tiers = sorted(
        policy_tiers, key=lambda t: t.min_hours_before_departure, reverse=True
    )
    matched: PolicyTier | None = None
    for tier in sorted_tiers:
        if delta_hours >= tier.min_hours_before_departure and (
            tier.max_hours_before_departure is None
            or delta_hours < tier.max_hours_before_departure
        ):
            matched = tier
            break

    if matched is None:
        return RefundEligibilityResult(
            eligible=False,
            reason="No active refund policy tier covers this cancellation window.",
            hours_before_departure=delta_hours,
            refund_percent=Decimal("0.00"),
            eligible_amount=Decimal("0.00"),
            policy_id=None,
            policy_code=None,
            policy_explanation="No matching policy tier configured.",
            is_provisional=True,
        )

    prov_tag = " [PROVISIONAL — awaiting owner approval]" if matched.is_provisional else ""
    eligible_amt = (passenger_fare * matched.refund_percent / Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    is_eligible = matched.refund_percent > Decimal("0")
    explanation = (
        f"{matched.policy_name}: {delta_hours}h before departure → "
        f"{matched.refund_percent}% refund (₹{eligible_amt} of ₹{passenger_fare:.2f}).{prov_tag}"
    )
    return RefundEligibilityResult(
        eligible=is_eligible,
        reason="Eligible under active refund policy." if is_eligible else f"Zero-refund cutoff window ({matched.policy_name}).",
        hours_before_departure=delta_hours,
        refund_percent=matched.refund_percent,
        eligible_amount=eligible_amt,
        policy_id=matched.policy_id,
        policy_code=matched.policy_code,
        policy_explanation=explanation,
        is_provisional=matched.is_provisional,
    )
