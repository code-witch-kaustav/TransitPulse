"""Unit tests for password hashing, JWT, webhook HMAC, and opaque PII-free QR tokens."""

from app.core.security import (
    create_access_token,
    decode_token,
    generate_opaque_qr_token,
    hash_password,
    sign_webhook_payload,
    verify_opaque_qr_token,
    verify_password,
    verify_webhook_signature,
)


def test_password_hash_and_verify():
    pw = "SuperSafeBusPass#2026"
    hashed = hash_password(pw)
    assert hashed != pw
    assert verify_password(pw, hashed) is True
    assert verify_password("WrongPassword", hashed) is False


def test_jwt_roundtrip():
    tok = create_access_token("u-1", "test@yatrabus.example", "passenger", "Test User")
    claims = decode_token(tok)
    assert claims["sub"] == "u-1"
    assert claims["role"] == "passenger"
    assert claims["type"] == "access"


def test_webhook_hmac_verification():
    body = b'{"event":"payment.success","amount":500}'
    sig = sign_webhook_payload(body)
    assert verify_webhook_signature(body, sig) is True
    assert verify_webhook_signature(body, "sha256=deadbeef") is False
    assert verify_webhook_signature(body + b" ", sig) is False


def test_opaque_qr_token_contains_no_pii():
    tok, tok_hash, nonce = generate_opaque_qr_token("TK-20261228-ABC123-01")
    assert tok.startswith("YBQR.TK-20261228-ABC123-01.")
    assert "Arjun" not in tok and "90000" not in tok
    ok, tid, check_hash = verify_opaque_qr_token(tok)
    assert ok is True
    assert tid == "TK-20261228-ABC123-01"
    assert check_hash == tok_hash
    bad_ok, _, _ = verify_opaque_qr_token(tok[:-1] + ("A" if tok[-1] != "A" else "B"))
    assert bad_ok is False
