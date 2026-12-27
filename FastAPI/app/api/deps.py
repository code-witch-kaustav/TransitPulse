"""FastAPI dependencies for DB sessions, JWT auth, and role checks."""

from __future__ import annotations

from uuid import UUID

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, UnauthorizedError
from app.core.security import decode_token
from app.db.models import User
from app.db.session import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if creds is None or not creds.credentials:
        raise UnauthorizedError("Missing bearer token.")
    try:
        payload = decode_token(creds.credentials)
    except Exception as exc:  # noqa: BLE001
        raise UnauthorizedError("Invalid or expired access token.") from exc
    if payload.get("type") != "access" or not payload.get("sub"):
        raise UnauthorizedError("Invalid token type.")
    user = db.get(User, UUID(payload["sub"]))
    if user is None or not user.is_active:
        raise UnauthorizedError("User account not found or inactive.")
    return user


def get_optional_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    if creds is None or not creds.credentials:
        return None
    try:
        payload = decode_token(creds.credentials)
        if payload.get("type") != "access" or not payload.get("sub"):
            return None
        user = db.get(User, UUID(payload["sub"]))
        return user if (user and user.is_active) else None
    except Exception:  # noqa: BLE001
        return None


def require_merchant(user: User = Depends(get_current_user)) -> User:
    if user.role not in {"merchant", "admin"}:
        raise ForbiddenError("Merchant or admin role required.")
    return user


def get_idempotency_key(
    x_idempotency_key: str | None = Header(default=None, alias="X-Idempotency-Key"),
) -> str | None:
    return x_idempotency_key.strip() if x_idempotency_key else None
