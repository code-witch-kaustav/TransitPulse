"""Authoritative public identifier generators.

Terminology invariant:
- Parent booking uses Booking ID (`booking_reference`), format `BK-YYYYMMDD-XXXXXX`.
- Each passenger ticket uses Ticket ID (`ticket_id`), format `TK-YYYYMMDD-XXXXXX-NN`.
"""

from __future__ import annotations

import secrets
import string
from datetime import datetime, timezone

_ALPHABET = string.ascii_uppercase + string.digits


def _date_tag() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%d")


def _rand_code(length: int = 6) -> str:
    return "".join(secrets.choice(_ALPHABET) for _ in range(length))


def new_booking_reference() -> str:
    return f"BK-{_date_tag()}-{_rand_code(6)}"


def new_ticket_id(booking_reference: str, index_one_based: int) -> str:
    # Derive ticket suffix from booking reference so groups are immediately readable
    core = booking_reference.removeprefix("BK-")
    return f"TK-{core}-{index_one_based:02d}"


def new_payment_reference() -> str:
    return f"PAY-{_date_tag()}-{_rand_code(6)}"


def new_refund_reference() -> str:
    return f"REF-{_date_tag()}-{_rand_code(6)}"


def new_simulator_refund_ref() -> str:
    return f"BP-SIM-REF-{_date_tag()}-{_rand_code(6)}"
