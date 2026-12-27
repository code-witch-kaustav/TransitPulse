"""Approved FastAPI-only tool client (zero direct Neon/DB/SQL access)."""

from __future__ import annotations

from typing import Any

import httpx

from app.config import get_ai_settings


class ApprovedFastAPITools:
    """Every method calls an approved FastAPI endpoint over HTTP with auth forwarding."""

    def __init__(self, auth_token: str | None = None) -> None:
        settings = get_ai_settings()
        self.base_url = settings.fastapi_base_url.rstrip("/")
        self.timeout = settings.ai_request_timeout_seconds
        self.headers: dict[str, str] = {}
        if auth_token:
            self.headers["Authorization"] = f"Bearer {auth_token}"

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.get(f"{self.base_url}{path}", params=params, headers=self.headers)
            if resp.status_code >= 400:
                return {"ok": False, "status_code": resp.status_code, "error": resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text}
            return {"ok": True, "data": resp.json()}

    def _post(self, path: str, json_body: dict[str, Any], idem_key: str | None = None) -> dict[str, Any]:
        hdrs = dict(self.headers)
        if idem_key:
            hdrs["X-Idempotency-Key"] = idem_key
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(f"{self.base_url}{path}", json=json_body, headers=hdrs)
            if resp.status_code >= 400:
                return {"ok": False, "status_code": resp.status_code, "error": resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text}
            return {"ok": True, "data": resp.json()}

    # Approved read-only tools
    def search_buses(
        self,
        source_city_id: str,
        destination_city_id: str,
        journey_date: str,
        departure_window: str | None = None,
        min_seats: int = 1,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {
            "source_city_id": source_city_id,
            "destination_city_id": destination_city_id,
            "journey_date": journey_date,
            "min_seats": min_seats,
        }
        if departure_window:
            params["departure_window"] = departure_window
        return self._get("/api/v1/trips", params=params)

    def get_route_details(self) -> dict[str, Any]:
        return self._get("/api/v1/routes")

    def check_seat_availability(self, trip_id: str, group_size: int = 3) -> dict[str, Any]:
        return self._get(f"/api/v1/trips/{trip_id}/seats", params={"group_size": group_size})

    def get_booking_details(self, booking_id_or_ref: str) -> dict[str, Any]:
        return self._get(f"/api/v1/bookings/{booking_id_or_ref}")

    def check_payment_status(self, payment_id: str) -> dict[str, Any]:
        return self._get(f"/api/v1/payments/{payment_id}")

    def check_refund_eligibility(self, booking_id: str, booking_passenger_id: str) -> dict[str, Any]:
        return self._get(
            "/api/v1/cancellations/eligibility",
            params={"booking_id": booking_id, "booking_passenger_id": booking_passenger_id},
        )

    def get_bus_faq(self) -> dict[str, Any]:
        return {
            "ok": True,
            "data": {
                "booking_id_vs_ticket_id": "Each family/group reservation has one Booking ID (BK-...). Each passenger receives their own unique Ticket ID (TK-...).",
                "ticket_downloads": "You can download a combined PDF, an individual PNG/JPEG ticket card per passenger, or all ticket cards as a ZIP.",
                "payment_simulator": "BusPay is a TEST PAYMENT SIMULATOR — no real money or real card details are collected.",
                "refund_policy": "Refund eligibility is calculated by FastAPI using configurable PROVISIONAL policy tiers (awaiting owner confirmation). Merchants approve or reject refund requests in BusPay UI.",
            },
        }

    # Approved confirmation-gated write tools (never executed without explicit user confirmation)
    def create_booking(self, payload: dict[str, Any], idempotency_key: str) -> dict[str, Any]:
        return self._post("/api/v1/bookings", payload, idem_key=idempotency_key)

    def cancel_booking(self, booking_id: str, reason: str) -> dict[str, Any]:
        return self._post(f"/api/v1/bookings/{booking_id}/cancel", {"reason": reason})

    def create_refund_request(self, payload: dict[str, Any], idempotency_key: str) -> dict[str, Any]:
        return self._post("/api/v1/refunds/requests", payload, idem_key=idempotency_key)
