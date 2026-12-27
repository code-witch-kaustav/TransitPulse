"""Authentication and user profile schemas."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str


class UserSummary(BaseModel):
    user_id: str
    email: EmailStr
    full_name: str
    phone: str | None = None
    role: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserSummary


class ProfileUpdateRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)


class SavedPassengerRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    age: int = Field(ge=1, le=120)
    gender: str | None = Field(default=None, max_length=16)
    phone: str | None = Field(default=None, max_length=20)
    email: EmailStr | None = None


class SavedPassengerOut(BaseModel):
    passenger_id: str
    full_name: str
    age: int
    gender: str | None
    phone: str | None
    email: str | None
