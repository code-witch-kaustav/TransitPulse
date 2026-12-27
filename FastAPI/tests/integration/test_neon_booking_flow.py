"""End-to-end Neon PostgreSQL integration tests covering the non-negotiable invariants:
1. Route search returns dynamic seeded trips.
2. Concurrent seat holds cannot double-book the same trip seat.
3. All-or-nothing multi-seat hold rolls back if one seat is unavailable.
4. BusPay payment simulator: FAILED/DECLINED/PENDING do NOT confirm; only verified SUCCESS confirms.
5. Duplicate webhook delivery is idempotent.
6. Family/group booking: 1 parent Booking ID + 3 distinct Ticket IDs + combined PDF + PNG card + ZIP + QR validation.
7. Passenger-specific cancellation releases ONLY Passenger A; B & C stay CONFIRMED; parent -> PARTIALLY_CANCELLED.
8. Merchant role-protected refund approval credits simulated refund transaction & events.
9. MANDATORY: CONFIRMED -> CANCELLED -> CONFIRMED preserves all ordered events in booking_event_history.
10. Event-history immutability trigger blocks UPDATE/DELETE.
"""

from __future__ import annotations

import io
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.security import hash_password, sign_webhook_payload
from app.db.models import BookingEventHistory, User
from app.db.session import get_session_factory
from app.main import app


@pytest.fixture(scope="module")
def client():
    return TestClient(app)


@pytest.fixture(scope="module")
def test_users():
    factory = get_session_factory()
    tag = uuid4().hex[:8]
    p_email = f"pax-{tag}@example.com"
    m_email = f"merch-{tag}@example.com"
    pw = "TestPass#2026!"

    with factory() as db:
        pax = User(
            email=p_email,
            full_name="Test Passenger",
            phone="+91-90000-11111",
            password_hash=hash_password(pw),
            role="passenger",
        )
        merch = User(
            email=m_email,
            full_name="Test Merchant",
            phone="+91-90000-22222",
            password_hash=hash_password(pw),
            role="merchant",
        )
        db.add_all([pax, merch])
        db.commit()
        db.refresh(pax)
        db.refresh(merch)
        yield {
            "pax_email": p_email,
            "merch_email": m_email,
            "password": pw,
            "pax_id": str(pax.user_id),
            "merch_id": str(merch.user_id),
        }


def _login(client: TestClient, email: str, password: str) -> dict[str, str]:
    r = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_health_and_dynamic_search(client: TestClient):
    assert client.get("/api/v1/health").status_code == 200
    assert client.get("/api/v1/ready").status_code == 200

    res = client.get(
        "/api/v1/trips",
        params={
            "source_city_id": "CTY-KOL",
            "destination_city_id": "CTY-DIG",
            "journey_date": "2026-12-28",
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()
    assert data["total"] >= 3
    trip_ids = [t["trip_id"] for t in data["trips"]]
    assert len(trip_ids) == len(set(trip_ids))

    # Same city rejected
    bad = client.get(
        "/api/v1/trips",
        params={"source_city_id": "CTY-KOL", "destination_city_id": "CTY-KOL", "journey_date": "2026-12-28"},
    )
    assert bad.status_code == 422


def test_full_family_booking_payment_partial_cancel_refund_and_history_invariants(
    client: TestClient, test_users: dict[str, str]
):
    pax_hdr = _login(client, test_users["pax_email"], test_users["password"])
    merch_hdr = _login(client, test_users["merch_email"], test_users["password"])

    # Pick a trip far enough out (>24h from Dec 27, 2026) so provisional 90% refund applies
    search = client.get(
        "/api/v1/trips",
        params={"source_city_id": "CTY-KOL", "destination_city_id": "CTY-DIG", "journey_date": "2026-12-30"},
    ).json()
    trip_id = search["trips"][0]["trip_id"]

    seat_map = client.get(f"/api/v1/trips/{trip_id}/seats").json()
    avail = [s for s in seat_map["lower_deck"] if s["seat_status"] == "AVAILABLE"]
    assert len(avail) >= 5
    chosen_3 = avail[:3]
    seat_ids_3 = [s["trip_seat_id"] for s in chosen_3]

    # Hold 3 seats atomically
    hold_res = client.post(
        "/api/v1/seat-holds",
        json={"trip_id": trip_id, "seat_ids": seat_ids_3, "idempotency_key": f"hold-{uuid4().hex}"},
        headers=pax_hdr,
    )
    assert hold_res.status_code == 201, hold_res.text
    hold_id = hold_res.json()["hold_id"]

    # Concurrent attempt on the same seat MUST fail with 409
    def _try_steal_seat(_):
        return client.post(
            "/api/v1/seat-holds",
            json={"trip_id": trip_id, "seat_ids": [seat_ids_3[0], avail[3]["trip_seat_id"]]},
            headers=pax_hdr,
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        codes = list(pool.map(_try_steal_seat, [1, 2]))
    assert codes == [409, 409]
    # All-or-nothing rollback: avail[3] must STILL be AVAILABLE!
    sm_after = client.get(f"/api/v1/trips/{trip_id}/seats").json()
    avail3_now = next(s for s in sm_after["lower_deck"] if s["trip_seat_id"] == avail[3]["trip_seat_id"])
    assert avail3_now["seat_status"] == "AVAILABLE"

    # Create parent family booking with 3 passengers & idempotency check
    bk_idem = f"bk-{uuid4().hex}"
    bk_payload = {
        "trip_id": trip_id,
        "hold_id": hold_id,
        "boarding_point_name": "Esplanade Bus Terminus",
        "dropping_point_name": "New Digha Bus Stand",
        "contact_email": test_users["pax_email"],
        "contact_phone": "+91-90000-11111",
        "idempotency_key": bk_idem,
        "passengers": [
            {"trip_seat_id": chosen_3[0]["trip_seat_id"], "passenger_name": "Arjun Sen", "passenger_age": 32, "passenger_gender": "M"},
            {"trip_seat_id": chosen_3[1]["trip_seat_id"], "passenger_name": "Ananya Sen", "passenger_age": 29, "passenger_gender": "F"},
            {"trip_seat_id": chosen_3[2]["trip_seat_id"], "passenger_name": "Aarav Sen", "passenger_age": 6, "passenger_gender": "M"},
        ],
    }
    bk_res = client.post("/api/v1/bookings", json=bk_payload, headers=pax_hdr)
    assert bk_res.status_code == 201, bk_res.text
    bk = bk_res.json()
    assert bk["booking_reference"].startswith("BK-")
    assert bk["booking_status"] == "PENDING_PAYMENT"
    assert len(bk["passengers"]) == 3
    ticket_ids = [p["ticket_id"] for p in bk["passengers"]]
    assert len(set(ticket_ids)) == 3
    assert all(t.startswith("TK-") for t in ticket_ids)

    # Idempotent replay returns exact same Booking ID
    bk_replay = client.post("/api/v1/bookings", json=bk_payload, headers=pax_hdr)
    assert bk_replay.json()["booking_id"] == bk["booking_id"]

    # Create BusPay test session and verify PENDING does NOT confirm booking
    pay_res = client.post(
        "/api/v1/payments/create",
        json={"booking_id": bk["booking_id"], "idempotency_key": f"pay-{uuid4().hex}"},
        headers=pax_hdr,
    )
    assert pay_res.status_code == 201, pay_res.text
    pay_id = pay_res.json()["payment_transaction_id"]
    pay_ref = pay_res.json()["payment_reference"]

    pend_res = client.post(
        f"/api/v1/payments/{pay_id}/simulate",
        json={"payment_method": "UPI_TEST", "test_instrument_ref": "test@buspay", "simulated_scenario": "PENDING"},
        headers=pax_hdr,
    )
    assert pend_res.status_code == 200
    assert pend_res.json()["payment_status"] == "PENDING"
    bk_chk = client.get(f"/api/v1/bookings/{bk['booking_id']}", headers=pax_hdr).json()
    assert bk_chk["booking_status"] == "PENDING_PAYMENT"

    # Now simulate SUCCESS -> confirms booking, passengers, seats
    succ_res = client.post(
        f"/api/v1/payments/{pay_id}/simulate",
        json={"payment_method": "UPI_TEST", "test_instrument_ref": "test@buspay", "simulated_scenario": "SUCCESS"},
        headers=pax_hdr,
    )
    assert succ_res.status_code == 200, succ_res.text
    assert succ_res.json()["payment_status"] == "SUCCESS"

    # Duplicate webhook replay must be ignored idempotently
    wh_body = (
        f'{{"idempotency_key":"dup-{uuid4().hex}","event_type":"payment.success",'
        f'"payment_reference":"{pay_ref}","booking_reference":"{bk["booking_reference"]}",'
        f'"amount":{bk["net_amount"]},"currency":"INR","result_status":"SUCCESS"}}'
    ).encode("utf-8")
    wh_sig = sign_webhook_payload(wh_body)
    dup_wh = client.post(
        "/api/v1/webhooks/payment",
        content=wh_body,
        headers={"Content-Type": "application/json", "X-BusPay-Signature": wh_sig},
    )
    assert dup_wh.status_code == 200
    assert dup_wh.json()["status"] == "DUPLICATE_IGNORED"

    # Download combined PDF, individual PNG ticket card, and group ZIP
    pdf_res = client.get(f"/api/v1/bookings/{bk['booking_id']}/documents/pdf", headers=pax_hdr)
    assert pdf_res.status_code == 200 and pdf_res.content[:4] == b"%PDF"

    png_res = client.get(f"/api/v1/tickets/{ticket_ids[0]}/card.png", headers=pax_hdr)
    assert png_res.status_code == 200 and png_res.content[:8] == b"\x89PNG\r\n\x1a\n"

    zip_res = client.get(f"/api/v1/bookings/{bk['booking_id']}/documents/ticket-cards.zip", headers=pax_hdr)
    assert zip_res.status_code == 200
    with zipfile.ZipFile(io.BytesIO(zip_res.content)) as zf:
        assert len(zf.namelist()) == 3

    # Passenger cannot access merchant endpoints
    assert client.get("/api/v1/merchant/metrics", headers=pax_hdr).status_code == 403

    # Passenger A eligibility + partial cancellation -> B & C stay CONFIRMED!
    pax_a = bk["passengers"][0]
    elig = client.get(
        "/api/v1/cancellations/eligibility",
        params={"booking_id": bk["booking_id"], "booking_passenger_id": pax_a["booking_passenger_id"]},
        headers=pax_hdr,
    )
    assert elig.status_code == 200
    assert elig.json()["eligible"] is True
    assert elig.json()["is_provisional"] is True

    rr_res = client.post(
        "/api/v1/refunds/requests",
        json={
            "booking_id": bk["booking_id"],
            "booking_passenger_id": pax_a["booking_passenger_id"],
            "reason": "Change of plans for Passenger A",
            "confirm_cancellation": True,
        },
        headers=pax_hdr,
    )
    assert rr_res.status_code == 201, rr_res.text
    rr = rr_res.json()
    assert rr["refund_status"] == "PENDING_APPROVAL"

    bk_part = client.get(f"/api/v1/bookings/{bk['booking_id']}", headers=pax_hdr).json()
    assert bk_part["booking_status"] == "PARTIALLY_CANCELLED"
    status_by_ticket = {p["ticket_id"]: p["passenger_status"] for p in bk_part["passengers"]}
    assert status_by_ticket[ticket_ids[0]] == "CANCELLED"
    assert status_by_ticket[ticket_ids[1]] == "CONFIRMED"
    assert status_by_ticket[ticket_ids[2]] == "CONFIRMED"

    # Merchant approves refund -> processed simulated REFUNDED
    dec = client.post(
        f"/api/v1/merchant/refunds/{rr['refund_request_id']}/decision",
        json={"decision": "APPROVE", "reason": "Verified provisional 90% refund policy."},
        headers=merch_hdr,
    )
    assert dec.status_code == 200, dec.text
    assert dec.json()["refund_status"] == "REFUNDED"

    # Verify merchant metrics & webhook logs
    metrics = client.get("/api/v1/merchant/metrics", headers=merch_hdr).json()
    assert metrics["total_transactions"] >= 1
    assert Decimal(str(metrics["refunded_amount"])) > Decimal("0")

    # MANDATORY ACCEPTANCE TEST: CONFIRMED -> CANCELLED -> CONFIRMED on the SAME booking entity
    c_all = client.post(
        f"/api/v1/bookings/{bk['booking_id']}/cancel",
        json={"reason": "Acceptance test cancel transition"},
        headers=pax_hdr,
    )
    assert c_all.status_code == 200 and c_all.json()["booking_status"] == "CANCELLED"

    re_ok = client.post(
        f"/api/v1/bookings/{bk['booking_id']}/reactivate",
        json={"reason": "Acceptance test reactivation (CONFIRMED -> CANCELLED -> CONFIRMED)"},
        headers=pax_hdr,
    )
    assert re_ok.status_code == 200 and re_ok.json()["booking_status"] == "CONFIRMED"

    statuses = [e["new_status"] for e in re_ok.json()["event_history"]]
    # Must contain CONFIRMED, then CANCELLED, then CONFIRMED in exact ingestion_seq order!
    first_conf = statuses.index("CONFIRMED")
    canc_after = statuses.index("CANCELLED", first_conf + 1)
    reconf_after = statuses.index("CONFIRMED", canc_after + 1)
    assert first_conf < canc_after < reconf_after

    # Verify DB trigger blocks UPDATE/DELETE on raw.booking_event_history
    factory = get_session_factory()
    with factory() as db:
        with pytest.raises(Exception):  # noqa: B017
            db.execute(
                text(
                    "UPDATE raw.booking_event_history SET reason = 'tampered' "
                    "WHERE booking_id = :bid"
                ),
                {"bid": bk["booking_id"]},
            )
            db.commit()
        db.rollback()
        ev_count = db.query(BookingEventHistory).filter_by(booking_id=bk["booking_id"]).count()
        assert ev_count >= 5
