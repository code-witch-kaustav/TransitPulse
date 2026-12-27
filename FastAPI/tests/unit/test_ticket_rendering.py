"""Unit tests for deterministic passenger ticket-card PNG/JPEG rendering."""

import io
from decimal import Decimal

from PIL import Image

from app.core.security import generate_opaque_qr_token
from app.services.ticket_service import render_passenger_card_bytes


def test_render_passenger_card_png_and_jpeg():
    qr_tok, _, _ = generate_opaque_qr_token("TK-20261228-A1B2C3-01")
    png_bytes = render_passenger_card_bytes(
        booking_reference="BK-20261228-A1B2C3",
        booking_status="CONFIRMED",
        ticket_id="TK-20261228-A1B2C3-01",
        passenger_name="Arjun Sen",
        passenger_age=32,
        passenger_gender="M",
        seat_label="L4A",
        fare_amount=Decimal("480.00"),
        passenger_status="CONFIRMED",
        operator_name="Bengal Express Travels",
        bus_name="Bengal Express Volvo AC",
        bus_type="AC_SEATER_2X2",
        source_city="Kolkata",
        dest_city="Digha",
        departure_str="28 Dec 2026, 06:30 AM IST",
        arrival_str="28 Dec 2026, 11:00 AM IST",
        boarding_point="Esplanade Bus Terminus",
        dropping_point="New Digha Bus Stand",
        qr_token=qr_tok,
        fmt="PNG",
    )
    img = Image.open(io.BytesIO(png_bytes))
    assert img.format == "PNG"
    assert img.size == (1000, 520)

    jpg_bytes = render_passenger_card_bytes(
        booking_reference="BK-20261228-A1B2C3",
        booking_status="PARTIALLY_CANCELLED",
        ticket_id="TK-20261228-A1B2C3-01",
        passenger_name="Arjun Sen",
        passenger_age=32,
        passenger_gender="M",
        seat_label="L4A",
        fare_amount=Decimal("480.00"),
        passenger_status="CANCELLED",
        operator_name="Bengal Express Travels",
        bus_name="Bengal Express Volvo AC",
        bus_type="AC_SEATER_2X2",
        source_city="Kolkata",
        dest_city="Digha",
        departure_str="28 Dec 2026, 06:30 AM IST",
        arrival_str="28 Dec 2026, 11:00 AM IST",
        boarding_point="Esplanade Bus Terminus",
        dropping_point="New Digha Bus Stand",
        qr_token=qr_tok,
        fmt="JPEG",
    )
    img_jpg = Image.open(io.BytesIO(jpg_bytes))
    assert img_jpg.format == "JPEG"
    assert img_jpg.size == (1000, 520)
