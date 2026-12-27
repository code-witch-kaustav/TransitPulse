"""Environment-backed application settings using pydantic-settings."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(str(PROJECT_ROOT / ".env"), ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    log_level: str = "INFO"

    database_url: str = ""
    neon_database_url: str = ""

    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:5174"

    jwt_secret: str = "dev-only-override-jwt-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 7

    buspay_webhook_secret: str = "dev-only-override-webhook-secret"
    ticket_qr_secret: str = "dev-only-override-qr-secret"
    seat_hold_ttl_minutes: int = 10

    # Provisional refund policy defaults — awaiting business-owner confirmation
    refund_policy_provisional: bool = True
    refund_full_window_hours: int = 24
    refund_full_percent: float = 90.0
    refund_partial_window_hours: int = 6
    refund_partial_percent: float = 50.0
    refund_min_window_hours: int = 2
    refund_late_percent: float = 0.0

    # Enable controlled reactivation endpoint ONLY in dev/test for the mandatory
    # CONFIRMED -> CANCELLED -> CONFIRMED history acceptance test.
    allow_test_reactivation: bool = True

    @property
    def effective_database_url(self) -> str:
        raw = (self.database_url or self.neon_database_url).strip()
        if not raw:
            raise RuntimeError("DATABASE_URL (or NEON_DATABASE_URL) must be configured.")
        # Normalize for SQLAlchemy 2 + Psycopg 3 driver
        if raw.startswith("postgresql://"):
            return "postgresql+psycopg://" + raw[len("postgresql://") :]
        if raw.startswith("postgres://"):
            return "postgresql+psycopg://" + raw[len("postgres://") :]
        return raw

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
