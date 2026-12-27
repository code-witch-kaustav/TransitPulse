"""Health and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.db.session import check_db_ready

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "bus-booking-fastapi"}


@router.get("/ready")
def ready():
    ok, detail = check_db_ready()
    code = 200 if ok else 503
    return JSONResponse(status_code=code, content={"ready": ok, "database": detail})
