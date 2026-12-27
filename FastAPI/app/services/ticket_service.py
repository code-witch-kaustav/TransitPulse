"""Deterministic Ticket Rendering Service:
1. Combined PDF ticket (ReportLab) for the parent booking + all passengers.
2. Individual passenger ticket-card PNG / JPEG images (Pillow + qrcode).
3. Combined ZIP archive of all passenger ticket-card images for group bookings.
4. Opaque HMAC QR token verification against authoritative DB ticket state.

Zero passenger PII is embedded inside the QR code payload.
"""

from __future__ import annotations

import hashlib
import io
import zipfile
from datetime import timedelta, timezone
from decimal import Decimal
from uuid import UUID

import qrcode
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, NotFoundError
from app.core.security import generate_opaque_qr_token, verify_opaque_qr_token
from app.db.models import (
    Booking,
    BookingPassenger,
    Bus,
    City,
    Operator,
    Route,
    TicketDocument,
    Trip,
    User,
)
from app.schemas.booking import TicketValidationOut

IST = timezone(timedelta(hours=5, minutes=30))


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold
        else ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for path in candidates:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    return ImageFont.load_default()


def _make_qr_image(payload: str, box_size: int = 8) -> Image.Image:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=2,
    )
    qr.add_data(payload)
    qr.make(fit=True)
    return qr.make_image(fill_color="#0F172A", back_color="#FFFFFF").convert("RGB")


def _fmt_ist(dt) -> str:
    return dt.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")


def _get_authorized_booking_context(db: Session, booking_id: UUID, user: User):
    booking = db.get(Booking, booking_id)
    if booking is None:
        raise NotFoundError("BOOKING_NOT_FOUND", "Booking not found.")
    if booking.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError("You do not have access to this booking's tickets.")
    trip = db.get(Trip, booking.trip_id)
    route = db.get(Route, trip.route_id)
    bus = db.get(Bus, trip.bus_id)
    op = db.get(Operator, trip.operator_id)
    cities = {c.city_id: c.city_name for c in db.scalars(select(City)).all()}
    passengers = list(
        db.scalars(
            select(BookingPassenger)
            .where(BookingPassenger.booking_id == booking.booking_id)
            .order_by(BookingPassenger.ticket_id.asc())
        ).all()
    )
    return booking, trip, route, bus, op, cities, passengers


def _record_document_metadata(
    db: Session,
    *,
    booking_id: UUID,
    booking_passenger_id: UUID | None,
    document_type: str,
    storage_key: str,
    payload_bytes: bytes,
) -> TicketDocument:
    content_hash = hashlib.sha256(payload_bytes).hexdigest()
    existing = db.scalar(
        select(TicketDocument)
        .where(
            TicketDocument.booking_id == booking_id,
            TicketDocument.booking_passenger_id == booking_passenger_id,
            TicketDocument.document_type == document_type,
            TicketDocument.status == "ACTIVE",
        )
        .order_by(TicketDocument.document_version.desc())
    )
    if existing is not None and existing.content_hash == content_hash:
        return existing
    next_version = 1
    if existing is not None:
        existing.status = "SUPERSEDED"
        next_version = existing.document_version + 1
    doc = TicketDocument(
        booking_id=booking_id,
        booking_passenger_id=booking_passenger_id,
        document_type=document_type,
        document_version=next_version,
        storage_key=storage_key,
        content_hash=content_hash,
        status="ACTIVE",
    )
    db.add(doc)
    db.commit()
    return doc


def render_passenger_card_bytes(
    *,
    booking_reference: str,
    booking_status: str,
    ticket_id: str,
    passenger_name: str,
    passenger_age: int,
    passenger_gender: str | None,
    seat_label: str,
    fare_amount: Decimal,
    passenger_status: str,
    operator_name: str,
    bus_name: str,
    bus_type: str,
    source_city: str,
    dest_city: str,
    departure_str: str,
    arrival_str: str,
    boarding_point: str,
    dropping_point: str,
    qr_token: str,
    fmt: str = "PNG",
) -> bytes:
    """Render a crisp 1000x520 boarding-pass style passenger ticket card (no browser screenshot)."""
    w, h = 1000, 520
    img = Image.new("RGB", (w, h), "#F8FAFC")
    draw = ImageDraw.Draw(img)

    # Outer card
    draw.rounded_rectangle([16, 16, w - 16, h - 16], radius=24, fill="#FFFFFF", outline="#CBD5E1", width=2)

    # Top header stripe
    is_cancelled = passenger_status == "CANCELLED"
    accent = "#DC2626" if is_cancelled else "#0F4C81"
    draw.rounded_rectangle([16, 16, w - 16, 108], radius=24, fill=accent)
    draw.rectangle([16, 76, w - 16, 108], fill=accent)

    # Status badge pill
    badge_bg = "#FEE2E2" if is_cancelled else ("#DCFCE7" if passenger_status == "CONFIRMED" else "#FEF3C7")
    badge_fg = "#991B1B" if is_cancelled else ("#166534" if passenger_status == "CONFIRMED" else "#92400E")

    f_title = _load_font(28, bold=True)
    f_sub = _load_font(16, bold=False)
    f_label = _load_font(13, bold=True)
    f_val = _load_font(20, bold=True)
    f_val_lg = _load_font(26, bold=True)
    f_mono = _load_font(17, bold=True)

    draw.text((48, 34), "YatraBus E-Ticket", font=f_title, fill="#FFFFFF")
    draw.text((48, 70), f"{operator_name}  •  {bus_name} ({bus_type.replace('_', ' ')})", font=f_sub, fill="#E2E8F0")

    # Right header Booking ID
    draw.text((690, 34), "BOOKING ID", font=f_label, fill="#BFDBFE")
    draw.text((690, 54), booking_reference, font=f_mono, fill="#FFFFFF")

    # Perforated vertical divider before QR stub
    for y in range(132, h - 36, 16):
        draw.line([(700, y), (700, y + 8)], fill="#CBD5E1", width=2)

    # Route headline
    draw.text((48, 134), "ROUTE", font=f_label, fill="#64748B")
    draw.text((48, 152), f"{source_city}  →  {dest_city}", font=f_val_lg, fill="#0F172A")

    # Status pill beside route
    pill_x0, pill_y0, pill_x1, pill_y1 = 490, 148, 670, 186
    draw.rounded_rectangle([pill_x0, pill_y0, pill_x1, pill_y1], radius=16, fill=badge_bg)
    draw.text((pill_x0 + 18, pill_y0 + 9), passenger_status.replace("_", " "), font=f_label, fill=badge_fg)

    # Ticket ID highlight bar
    draw.rounded_rectangle([48, 204, 670, 252], radius=10, fill="#F1F5F9", outline="#E2E8F0", width=1)
    draw.text((64, 219), "TICKET ID:", font=f_label, fill="#475569")
    draw.text((160, 215), ticket_id, font=f_mono, fill="#0F4C81" if not is_cancelled else "#991B1B")

    # Passenger details grid
    draw.text((48, 274), "PASSENGER", font=f_label, fill="#64748B")
    gender_txt = f" • {passenger_gender}" if passenger_gender else ""
    draw.text((48, 294), f"{passenger_name} ({passenger_age}{gender_txt})", font=f_val, fill="#0F172A")

    draw.text((415, 274), "SEAT", font=f_label, fill="#64748B")
    draw.text((415, 294), seat_label, font=f_val_lg, fill="#0F4C81")

    draw.text((540, 274), "FARE (INR)", font=f_label, fill="#64748B")
    draw.text((540, 294), f"INR {fare_amount:.2f}", font=f_val, fill="#0F172A")

    # Times & points
    draw.text((48, 352), "DEPARTURE & BOARDING", font=f_label, fill="#64748B")
    draw.text((48, 372), departure_str, font=f_sub, fill="#0F172A")
    draw.text((48, 396), boarding_point, font=f_sub, fill="#475569")

    draw.text((375, 352), "ARRIVAL & DROPPING", font=f_label, fill="#64748B")
    draw.text((375, 372), arrival_str, font=f_sub, fill="#0F172A")
    draw.text((375, 396), dropping_point, font=f_sub, fill="#475569")

    # Footer note
    footer_note = (
        "CANCELLED — NOT VALID FOR TRAVEL"
        if is_cancelled
        else f"Parent Booking Status: {booking_status}  •  BusPay Test Simulator Ticket"
    )
    draw.text((48, 456), footer_note, font=f_label, fill="#DC2626" if is_cancelled else "#64748B")

    # QR Stub (right side)
    qr_img = _make_qr_image(qr_token, box_size=6).resize((210, 210))
    img.paste(qr_img, (735, 160))
    draw.text((735, 384), "SCAN TO VALIDATE", font=f_label, fill="#0F172A")
    draw.text((735, 406), "Opaque HMAC token only.", font=_load_font(12), fill="#64748B")
    draw.text((735, 424), "No personal data inside QR.", font=_load_font(12), fill="#64748B")
    if is_cancelled:
        draw.text((735, 456), "INVALID / REVOKED", font=f_label, fill="#DC2626")

    buf = io.BytesIO()
    if fmt.upper() in {"JPG", "JPEG"}:
        img.save(buf, format="JPEG", quality=92)
    else:
        img.save(buf, format="PNG")
    return buf.getvalue()


def generate_combined_pdf(db: Session, booking_id: UUID, user: User) -> tuple[str, bytes]:
    booking, trip, route, bus, op, cities, passengers = _get_authorized_booking_context(
        db, booking_id, user
    )
    src_city = cities.get(route.source_city_id, route.source_city_id)
    dst_city = cities.get(route.destination_city_id, route.destination_city_id)

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Header band
    c.setFillColor(colors.HexColor("#0F4C81"))
    c.rect(0, height - 34 * mm, width, 34 * mm, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(16 * mm, height - 15 * mm, "YatraBus — Combined Group E-Ticket")
    c.setFont("Helvetica", 10)
    c.drawString(
        16 * mm,
        height - 22 * mm,
        f"{op.operator_name}  |  {bus.bus_name} ({bus.bus_type.replace('_', ' ')})",
    )
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(width - 16 * mm, height - 15 * mm, f"Booking ID: {booking.booking_reference}")
    c.setFont("Helvetica", 9)
    c.drawRightString(width - 16 * mm, height - 22 * mm, f"Status: {booking.booking_status}")

    # Journey summary box
    y = height - 48 * mm
    c.setFillColor(colors.HexColor("#F8FAFC"))
    c.setStrokeColor(colors.HexColor("#CBD5E1"))
    c.roundRect(14 * mm, y - 24 * mm, width - 28 * mm, 26 * mm, 4, fill=1, stroke=1)
    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 14)
    c.drawString(20 * mm, y - 7 * mm, f"{src_city}  →  {dst_city}")
    c.setFont("Helvetica", 9.5)
    c.drawString(20 * mm, y - 14 * mm, f"Departure: {_fmt_ist(trip.departure_time)}   |   Boarding: {booking.boarding_point_name or src_city}")
    c.drawString(20 * mm, y - 20 * mm, f"Arrival:   {_fmt_ist(trip.arrival_time)}   |   Dropping: {booking.dropping_point_name or dst_city}")
    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(width - 20 * mm, y - 7 * mm, f"Net Paid: INR {booking.net_amount:.2f}")
    c.setFont("Helvetica", 8.5)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawRightString(width - 20 * mm, y - 14 * mm, f"Refunded: INR {booking.refunded_amount:.2f}")
    c.drawRightString(width - 20 * mm, y - 20 * mm, f"Total Passengers: {len(passengers)}")

    # Active passenger cards section
    y -= 36 * mm
    active_passengers = [p for p in passengers if p.passenger_status != "CANCELLED"]
    cancelled_passengers = [p for p in passengers if p.passenger_status == "CANCELLED"]

    c.setFillColor(colors.HexColor("#0F172A"))
    c.setFont("Helvetica-Bold", 12)
    c.drawString(16 * mm, y, f"Active / Current Passenger Tickets ({len(active_passengers)})")
    y -= 6 * mm

    for bp in active_passengers:
        if y < 48 * mm:
            c.showPage()
            y = height - 22 * mm
        qr_token, qr_hash, nonce = generate_opaque_qr_token(bp.ticket_id, nonce=bp.qr_token_nonce)
        if not bp.qr_token_hash:
            bp.qr_token_hash = qr_hash
            bp.qr_token_nonce = nonce

        c.setFillColor(colors.white)
        c.setStrokeColor(colors.HexColor("#CBD5E1"))
        c.roundRect(14 * mm, y - 28 * mm, width - 28 * mm, 26 * mm, 3, fill=1, stroke=1)

        c.setFillColor(colors.HexColor("#0F4C81"))
        c.setFont("Helvetica-Bold", 10.5)
        c.drawString(20 * mm, y - 8 * mm, f"Ticket ID: {bp.ticket_id}")
        c.setFillColor(colors.HexColor("#166534") if bp.passenger_status == "CONFIRMED" else colors.HexColor("#92400E"))
        c.drawString(115 * mm, y - 8 * mm, bp.passenger_status)

        c.setFillColor(colors.HexColor("#0F172A"))
        c.setFont("Helvetica-Bold", 10)
        c.drawString(20 * mm, y - 15 * mm, f"{bp.passenger_name} (Age {bp.passenger_age}, {bp.passenger_gender or 'N/A'})")
        c.setFont("Helvetica", 9.5)
        c.drawString(20 * mm, y - 22 * mm, f"Seat: {bp.seat_label}   |   Fare: INR {bp.fare_amount:.2f}")

        qr_img = _make_qr_image(qr_token, box_size=4)
        qr_buf = io.BytesIO()
        qr_img.save(qr_buf, format="PNG")
        qr_buf.seek(0)
        c.drawImage(ImageReader(qr_buf), width - 38 * mm, y - 26 * mm, width=21 * mm, height=21 * mm)
        y -= 31 * mm

    if cancelled_passengers:
        y -= 6 * mm
        c.setFillColor(colors.HexColor("#991B1B"))
        c.setFont("Helvetica-Bold", 11)
        c.drawString(16 * mm, y, f"Cancelled Passengers (NOT valid for travel) ({len(cancelled_passengers)})")
        y -= 6 * mm
        for bp in cancelled_passengers:
            c.setFillColor(colors.HexColor("#FEF2F2"))
            c.setStrokeColor(colors.HexColor("#FECACA"))
            c.roundRect(14 * mm, y - 13 * mm, width - 28 * mm, 12 * mm, 2, fill=1, stroke=1)
            c.setFillColor(colors.HexColor("#991B1B"))
            c.setFont("Helvetica", 9)
            c.drawString(
                20 * mm,
                y - 8.5 * mm,
                f"Ticket ID: {bp.ticket_id}  |  {bp.passenger_name}  |  Released Seat: {bp.seat_label}  |  CANCELLED (Revoked)",
            )
            y -= 15 * mm

    c.setFillColor(colors.HexColor("#64748B"))
    c.setFont("Helvetica", 8)
    c.drawString(
        16 * mm,
        14 * mm,
        "BusPay TEST PAYMENT SIMULATOR ticket — no real money transacted. QR codes contain opaque HMAC tokens only (no PII).",
    )
    c.showPage()
    c.save()
    pdf_bytes = buf.getvalue()
    _record_document_metadata(
        db,
        booking_id=booking.booking_id,
        booking_passenger_id=None,
        document_type="COMBINED_PDF",
        storage_key=f"on-demand/bookings/{booking.booking_reference}/combined.pdf",
        payload_bytes=pdf_bytes,
    )
    return f"{booking.booking_reference}-tickets.pdf", pdf_bytes


def generate_passenger_ticket_card(
    db: Session, ticket_id: str, user: User, fmt: str = "PNG"
) -> tuple[str, bytes]:
    bp = db.scalar(select(BookingPassenger).where(BookingPassenger.ticket_id == ticket_id))
    if bp is None:
        raise NotFoundError("TICKET_NOT_FOUND", f"Ticket {ticket_id} was not found.")
    booking, trip, route, bus, op, cities, _ = _get_authorized_booking_context(
        db, bp.booking_id, user
    )
    src_city = cities.get(route.source_city_id, route.source_city_id)
    dst_city = cities.get(route.destination_city_id, route.destination_city_id)

    qr_token, qr_hash, nonce = generate_opaque_qr_token(bp.ticket_id, nonce=bp.qr_token_nonce)
    if not bp.qr_token_hash:
        bp.qr_token_hash = qr_hash
        bp.qr_token_nonce = nonce

    data = render_passenger_card_bytes(
        booking_reference=booking.booking_reference,
        booking_status=booking.booking_status,
        ticket_id=bp.ticket_id,
        passenger_name=bp.passenger_name,
        passenger_age=bp.passenger_age,
        passenger_gender=bp.passenger_gender,
        seat_label=bp.seat_label,
        fare_amount=bp.fare_amount,
        passenger_status=bp.passenger_status,
        operator_name=op.operator_name,
        bus_name=bus.bus_name,
        bus_type=bus.bus_type,
        source_city=src_city,
        dest_city=dst_city,
        departure_str=_fmt_ist(trip.departure_time),
        arrival_str=_fmt_ist(trip.arrival_time),
        boarding_point=booking.boarding_point_name or src_city,
        dropping_point=booking.dropping_point_name or dst_city,
        qr_token=qr_token,
        fmt=fmt,
    )
    ext = "jpg" if fmt.upper() in {"JPG", "JPEG"} else "png"
    doc_type = "TICKET_CARD_JPEG" if ext == "jpg" else "TICKET_CARD_PNG"
    _record_document_metadata(
        db,
        booking_id=booking.booking_id,
        booking_passenger_id=bp.booking_passenger_id,
        document_type=doc_type,
        storage_key=f"on-demand/tickets/{bp.ticket_id}/card.{ext}",
        payload_bytes=data,
    )
    return f"{bp.ticket_id}.{ext}", data


def generate_ticket_cards_zip(db: Session, booking_id: UUID, user: User) -> tuple[str, bytes]:
    booking, trip, route, bus, op, cities, passengers = _get_authorized_booking_context(
        db, booking_id, user
    )
    src_city = cities.get(route.source_city_id, route.source_city_id)
    dst_city = cities.get(route.destination_city_id, route.destination_city_id)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for bp in passengers:
            qr_token, qr_hash, nonce = generate_opaque_qr_token(bp.ticket_id, nonce=bp.qr_token_nonce)
            if not bp.qr_token_hash:
                bp.qr_token_hash = qr_hash
                bp.qr_token_nonce = nonce
            png_bytes = render_passenger_card_bytes(
                booking_reference=booking.booking_reference,
                booking_status=booking.booking_status,
                ticket_id=bp.ticket_id,
                passenger_name=bp.passenger_name,
                passenger_age=bp.passenger_age,
                passenger_gender=bp.passenger_gender,
                seat_label=bp.seat_label,
                fare_amount=bp.fare_amount,
                passenger_status=bp.passenger_status,
                operator_name=op.operator_name,
                bus_name=bus.bus_name,
                bus_type=bus.bus_type,
                source_city=src_city,
                dest_city=dst_city,
                departure_str=_fmt_ist(trip.departure_time),
                arrival_str=_fmt_ist(trip.arrival_time),
                boarding_point=booking.boarding_point_name or src_city,
                dropping_point=booking.dropping_point_name or dst_city,
                qr_token=qr_token,
                fmt="PNG",
            )
            zf.writestr(f"{bp.ticket_id}.png", png_bytes)

    zip_bytes = buf.getvalue()
    _record_document_metadata(
        db,
        booking_id=booking.booking_id,
        booking_passenger_id=None,
        document_type="TICKET_CARDS_ZIP",
        storage_key=f"on-demand/bookings/{booking.booking_reference}/ticket-cards.zip",
        payload_bytes=zip_bytes,
    )
    return f"{booking.booking_reference}-ticket-cards.zip", zip_bytes


def validate_ticket_qr(db: Session, qr_token: str) -> TicketValidationOut:
    ok, ticket_id, tok_hash = verify_opaque_qr_token(qr_token)
    if not ok or not ticket_id or not tok_hash:
        return TicketValidationOut(
            valid=False,
            ticket_id=None,
            booking_reference=None,
            passenger_status=None,
            booking_status=None,
            message="Invalid or tampered QR validation token.",
        )

    bp = db.scalar(select(BookingPassenger).where(BookingPassenger.ticket_id == ticket_id))
    if bp is None or bp.qr_token_hash != tok_hash:
        return TicketValidationOut(
            valid=False,
            ticket_id=ticket_id,
            booking_reference=None,
            passenger_status=None,
            booking_status=None,
            message="Ticket reference not recognized or token revoked.",
        )

    booking = db.get(Booking, bp.booking_id)
    if bp.passenger_status != "CONFIRMED" or booking.booking_status not in {"CONFIRMED", "PARTIALLY_CANCELLED"}:
        return TicketValidationOut(
            valid=False,
            ticket_id=bp.ticket_id,
            booking_reference=booking.booking_reference,
            passenger_status=bp.passenger_status,
            booking_status=booking.booking_status,
            message=f"Ticket is NOT valid for travel (status: {bp.passenger_status}).",
        )

    return TicketValidationOut(
        valid=True,
        ticket_id=bp.ticket_id,
        booking_reference=booking.booking_reference,
        passenger_status=bp.passenger_status,
        booking_status=booking.booking_status,
        message="Ticket verified and valid for travel.",
    )
