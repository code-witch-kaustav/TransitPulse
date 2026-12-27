"""Authentication, user profile, and saved-passenger services."""

from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.db.models import Passenger, User
from app.schemas.auth import (
    LoginRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    SavedPassengerRequest,
    TokenResponse,
    UserSummary,
)


def _to_summary(user: User) -> UserSummary:
    return UserSummary(
        user_id=str(user.user_id),
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role,
    )


def _issue_tokens(user: User) -> TokenResponse:
    settings = get_settings()
    return TokenResponse(
        access_token=create_access_token(
            str(user.user_id), user.email, user.role, user.full_name
        ),
        refresh_token=create_refresh_token(str(user.user_id)),
        expires_in=settings.access_token_expire_minutes * 60,
        user=_to_summary(user),
    )


def register_user(db: Session, body: RegisterRequest) -> TokenResponse:
    email = body.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise ConflictError("EMAIL_EXISTS", "An account with this email already exists.")
    user = User(
        email=email,
        full_name=body.full_name.strip(),
        phone=body.phone.strip() if body.phone else None,
        password_hash=hash_password(body.password),
        role="passenger",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _issue_tokens(user)


def login_user(db: Session, body: LoginRequest) -> TokenResponse:
    email = body.email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not user.is_active or not verify_password(body.password, user.password_hash):
        raise UnauthorizedError("Invalid email or password.")
    return _issue_tokens(user)


def refresh_tokens(db: Session, refresh_token: str) -> TokenResponse:
    try:
        payload = decode_token(refresh_token)
    except Exception as exc:  # noqa: BLE001
        raise UnauthorizedError("Invalid or expired refresh token.") from exc
    if payload.get("type") != "refresh" or not payload.get("sub"):
        raise UnauthorizedError("Invalid token type.")
    user = db.get(User, UUID(payload["sub"]))
    if user is None or not user.is_active:
        raise UnauthorizedError("Account is inactive or missing.")
    return _issue_tokens(user)


def update_profile(db: Session, user: User, body: ProfileUpdateRequest) -> UserSummary:
    user.full_name = body.full_name.strip()
    user.phone = body.phone.strip() if body.phone else None
    db.commit()
    db.refresh(user)
    return _to_summary(user)


def list_saved_passengers(db: Session, user: User) -> list[Passenger]:
    return list(
        db.scalars(
            select(Passenger)
            .where(Passenger.owner_user_id == user.user_id, Passenger.is_saved_profile.is_(True))
            .order_by(Passenger.created_at.desc())
        ).all()
    )


def create_saved_passenger(db: Session, user: User, body: SavedPassengerRequest) -> Passenger:
    p = Passenger(
        owner_user_id=user.user_id,
        full_name=body.full_name.strip(),
        age=body.age,
        gender=body.gender,
        phone=body.phone,
        email=str(body.email) if body.email else None,
        is_saved_profile=True,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def delete_saved_passenger(db: Session, user: User, passenger_id: UUID) -> None:
    p = db.scalar(
        select(Passenger).where(
            Passenger.passenger_id == passenger_id,
            Passenger.owner_user_id == user.user_id,
            Passenger.is_saved_profile.is_(True),
        )
    )
    if p is None:
        raise NotFoundError("PASSENGER_NOT_FOUND", "Saved passenger profile not found.")
    db.delete(p)
    db.commit()
