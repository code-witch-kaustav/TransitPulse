"""Bookings, passenger tickets, PDF/PNG/JPEG/ZIP downloads, and QR validation endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_idempotency_key
from app.core.errors import ForbiddenError, NotFoundError
from app.db.models import Booking, BookingPassenger, User
from app.db.session import get_db
from app.schemas.booking import (
    BookingDetailOut,
    CreateBookingRequest,
    ReactivateBookingRequest,
    TicketValidationOut,
)
from app.services import booking_service, ticket_service

router = APIRouter(tags=["bookings-and-tickets"])


class CancelBookingBody(BaseModel):
    reason: str = Field(default="Customer requested full booking cancellation", min_length=3, max_length=400)


@router.post("/bookings", response_model=BookingDetailOut, status_code=201)
def create_booking(
    body: CreateBookingRequest,
    user: User = Depends(get_current_user),
    idem_header: str | None = Depends(get_idempotency_key),
    db: Session = Depends(get_db),
):
    if not body.idempotency_key and idem_header:
        body.idempotency_key = idem_header
    return booking_service.create_booking(db, user, body)


@router.get("/bookings", response_model=list[BookingDetailOut])
def my_bookings(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.list_my_bookings(db, user)


@router.get("/bookings/{booking_id_or_ref}", response_model=BookingDetailOut)
def get_booking(
    booking_id_or_ref: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.get_booking_for_user(db, booking_id_or_ref, user)


@router.post("/bookings/{booking_id}/cancel", response_model=BookingDetailOut)
def cancel_booking(
    booking_id: UUID,
    body: CancelBookingBody,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.cancel_booking_all_passengers(db, booking_id, user, body.reason)


@router.post("/bookings/{booking_id}/reactivate", response_model=BookingDetailOut)
def reactivate_booking(
    booking_id: UUID,
    body: ReactivateBookingRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return booking_service.reactivate_booking_for_history_test(db, booking_id, user, body.reason)


@router.get("/bookings/{booking_id}/documents/pdf")
def download_combined_pdf(
    booking_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename, data = ticket_service.generate_combined_pdf(db, booking_id, user)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/bookings/{booking_id}/documents/ticket-cards.zip")
def download_ticket_cards_zip(
    booking_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename, data = ticket_service.generate_ticket_cards_zip(db, booking_id, user)
    return Response(
        content=data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/tickets/validate", response_model=TicketValidationOut)
def validate_qr(token: str = Query(..., min_length=10), db: Session = Depends(get_db)):
    return ticket_service.validate_ticket_qr(db, token)


@router.get("/tickets/{ticket_id}")
def get_ticket_detail(
    ticket_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    bp = db.scalar(select(BookingPassenger).where(BookingPassenger.ticket_id == ticket_id))
    if bp is None:
        raise NotFoundError("TICKET_NOT_FOUND", f"Ticket {ticket_id} was not found.")
    booking = db.get(Booking, bp.booking_id)
    if booking.user_id != user.user_id and user.role not in {"merchant", "admin"}:
        raise ForbiddenError()
    return {
        "ticket_id": bp.ticket_id,
        "booking_id": str(booking.booking_id),
        "booking_reference": booking.booking_reference,
        "booking_status": booking.booking_status,
        "passenger_name": bp.passenger_name,
        "passenger_age": bp.passenger_age,
        "seat_label": bp.seat_label,
        "fare_amount": str(bp.fare_amount),
        "passenger_status": bp.passenger_status,
        "download_png_url": f"/api/v1/tickets/{bp.ticket_id}/card.png",
        "download_jpg_url": f"/api/v1/tickets/{bp.ticket_id}/card.jpg",
        "download_pdf_url": f"/api/v1/bookings/{booking.booking_id}/documents/pdf",
        "download_zip_url": f"/api/v1/bookings/{booking.booking_id}/documents/ticket-cards.zip",
    }


@router.get("/tickets/{ticket_id}/card.png")
def download_ticket_card_png(
    ticket_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename, data = ticket_service.generate_passenger_ticket_card(db, ticket_id, user, fmt="PNG")
    return Response(
        content=data,
        media_type="image/png",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/tickets/{ticket_id}/card.jpg")
def download_ticket_card_jpg(
    ticket_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    filename, data = ticket_service.generate_passenger_ticket_card(db, ticket_id, user, fmt="JPEG")
    return Response(
        content=data,
        media_type="image/jpeg",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
