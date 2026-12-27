"""Password hashing (bcrypt), JWT tokens, BusPay webhook HMAC, and opaque QR tokens."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
import jwt

from app.core.config import get_settings


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: str, email: str, role: str, full_name: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": user_id,
        "email": email,
        "role": role,
        "name": full_name,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: str) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": user_id,
        "type": "refresh",
        "jti": secrets.token_hex(16),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(days=settings.refresh_token_expire_days)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def sign_webhook_payload(raw_body: bytes) -> str:
    settings = get_settings()
    digest = hmac.new(
        settings.buspay_webhook_secret.encode("utf-8"), raw_body, hashlib.sha256
    ).hexdigest()
    return f"sha256={digest}"


def verify_webhook_signature(raw_body: bytes, signature_header: str | None) -> bool:
    if not signature_header:
        return False
    expected = sign_webhook_payload(raw_body)
    return hmac.compare_digest(expected, signature_header.strip())


def generate_opaque_qr_token(ticket_id: str, nonce: str | None = None) -> tuple[str, str, str]:
    """Generate an opaque HMAC-signed QR token containing NO passenger PII.

    Returns (qr_token_string, qr_token_hash, nonce).
    """
    settings = get_settings()
    tok_nonce = nonce or secrets.token_urlsafe(12)
    msg = f"{ticket_id}.{tok_nonce}".encode("utf-8")
    sig = hmac.new(
        settings.ticket_qr_secret.encode("utf-8"), msg, hashlib.sha256
    ).digest()
    sig_b64 = base64.urlsafe_b64encode(sig[:18]).decode("ascii").rstrip("=")
    token = f"YBQR.{ticket_id}.{tok_nonce}.{sig_b64}"
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return token, token_hash, tok_nonce


def verify_opaque_qr_token(token: str) -> tuple[bool, str | None, str | None]:
    """Verify QR token HMAC structure. Returns (valid, ticket_id, token_hash)."""
    parts = token.strip().split(".")
    if len(parts) != 4 or parts[0] != "YBQR":
        return False, None, None
    _, ticket_id, nonce, sig = parts
    expected_token, expected_hash, _ = generate_opaque_qr_token(ticket_id, nonce=nonce)
    if not hmac.compare_digest(expected_token, token.strip()):
        return False, None, None
    return True, ticket_id, expected_hash
