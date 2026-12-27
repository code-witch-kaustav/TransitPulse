"""Parent booking status aggregation rules from child passenger statuses."""

from __future__ import annotations

from collections.abc import Iterable


def aggregate_booking_status(
    passenger_statuses: Iterable[str],
    current_booking_status: str,
) -> str:
    """Compute the parent booking status from its passenger ticket statuses."""
    statuses = list(passenger_statuses)
    if not statuses:
        return current_booking_status

    if current_booking_status in {"PENDING_PAYMENT", "EXPIRED", "FAILED"}:
        if all(s == "CONFIRMED" for s in statuses):
            return "CONFIRMED"
        return current_booking_status

    confirmed = sum(1 for s in statuses if s == "CONFIRMED")
    cancelled = sum(1 for s in statuses if s == "CANCELLED")
    pending_cancel = sum(1 for s in statuses if s == "CANCELLATION_PENDING")

    if confirmed == len(statuses):
        return "CONFIRMED"
    if cancelled == len(statuses):
        return "CANCELLED"
    if confirmed >= 1 and (cancelled >= 1 or pending_cancel >= 1):
        return "PARTIALLY_CANCELLED"
    if pending_cancel >= 1 and cancelled >= 1:
        return "PARTIALLY_CANCELLED"
    return current_booking_status
