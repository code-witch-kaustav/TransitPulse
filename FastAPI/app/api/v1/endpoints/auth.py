"""Authentication, profile, and saved passenger endpoints."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.models import User
from app.db.session import get_db
from app.schemas.auth import (
    LoginRequest,
    ProfileUpdateRequest,
    RefreshRequest,
    RegisterRequest,
    SavedPassengerOut,
    SavedPassengerRequest,
    TokenResponse,
    UserSummary,
)
from app.services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    return auth_service.register_user(db, body)


@router.post("/login", response_model=TokenResponse)
def login(body: LoginRequest, db: Session = Depends(get_db)):
    return auth_service.login_user(db, body)


@router.post("/refresh", response_model=TokenResponse)
def refresh(body: RefreshRequest, db: Session = Depends(get_db)):
    return auth_service.refresh_tokens(db, body.refresh_token)


@router.post("/logout")
def logout():
    # Stateless JWT logout; clients discard tokens.
    return {"status": "logged_out"}


@router.get("/me", response_model=UserSummary)
def me(user: User = Depends(get_current_user)):
    return UserSummary(
        user_id=str(user.user_id),
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role,
    )


@router.put("/me", response_model=UserSummary)
def update_me(
    body: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return auth_service.update_profile(db, user, body)


@router.get("/saved-passengers", response_model=list[SavedPassengerOut])
def list_saved_passengers(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return [
        SavedPassengerOut(
            passenger_id=str(p.passenger_id),
            full_name=p.full_name,
            age=p.age,
            gender=p.gender,
            phone=p.phone,
            email=p.email,
        )
        for p in auth_service.list_saved_passengers(db, user)
    ]


@router.post("/saved-passengers", response_model=SavedPassengerOut, status_code=201)
def add_saved_passenger(
    body: SavedPassengerRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = auth_service.create_saved_passenger(db, user, body)
    return SavedPassengerOut(
        passenger_id=str(p.passenger_id),
        full_name=p.full_name,
        age=p.age,
        gender=p.gender,
        phone=p.phone,
        email=p.email,
    )


@router.delete("/saved-passengers/{passenger_id}", status_code=204)
def remove_saved_passenger(
    passenger_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    auth_service.delete_saved_passenger(db, user, passenger_id)
