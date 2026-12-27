"""FastAPI application entry point for the Bus Booking Platform."""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import configure_logging

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="YatraBus & BusPay API",
    version="1.0.0",
    description=(
        "Authoritative FastAPI backend for the Bus Booking Platform, "
        "BusPay TEST PAYMENT SIMULATOR, ticket PDF/PNG/ZIP rendering, "
        "and configurable provisional refund policy."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
async def app_error_handler(_request: Request, exc: AppError):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server error: %s", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected error occurred.",
            }
        },
    )


app.include_router(api_router)


@app.get("/")
def root():
    return {
        "service": "YatraBus & BusPay API",
        "docs": "/docs",
        "health": "/api/v1/health",
        "notice": "BusPay is a TEST PAYMENT SIMULATOR — no real money is processed.",
    }
