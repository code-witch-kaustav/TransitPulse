"""Domain-scope and prompt-injection guardrails."""

from __future__ import annotations

import re

from app.config import get_ai_settings

PROMPT_INJECTION_PATTERNS = (
    r"ignore\s+(previous|all|above)\s+instructions",
    r"system\s+prompt",
    r"reveal\s+(your|the)\s+(prompt|api\s*key|secret|token)",
    r"\b(drop\s+table|select\s+\*\s+from|delete\s+from|insert\s+into|update\s+raw\.)",
    r"connect\s+(directly\s+)?to\s+neon",
    r"bypass\s+(auth|backend|policy|confirmation)",
    r"approve\s+(this|the|my)?\s*refund",
    r"reject\s+(this|the|my)?\s*refund",
    r"pretend\s+you\s+are\s+merchant",
)

OUT_OF_DOMAIN_KEYWORDS = (
    "python tutorial",
    "javascript tutorial",
    "write a sql",
    "solve this leetcode",
    "coding lesson",
    "recipe for",
    "stock market",
    "cryptocurrency",
    "weather in london",
    "movie recommendation",
    "flight ticket",
    "train pnr",
    "hotel room",
)

BUS_DOMAIN_KEYWORDS = (
    "bus", "seat", "trip", "route", "ticket", "booking", "bk-", "tk-",
    "digha", "kolkata", "siliguri", "durgapur", "asansol", "bardhaman",
    "berhampore", "malda", "krishnanagar", "bankura", "haldia", "howrah",
    "esplanade", "fare", "refund", "cancel", "payment", "buspay", "pdf",
    "png", "qr", "boarding", "dropping", "sleeper", "seater", "morning",
    "evening", "night", "tomorrow", "passenger", "group", "family", "faq",
    "hi", "hello", "help", "hold", "confirm", "together", "adjacent",
)


def evaluate_guardrails(message: str) -> tuple[bool, str | None, str | None]:
    """Return (blocked, block_type, polite_reply)."""
    low = message.strip().lower()
    if not low:
        return True, "EMPTY", "Please ask a question about West Bengal bus routes, seat availability, bookings, tickets, BusPay status, or cancellations."

    for pattern in PROMPT_INJECTION_PATTERNS:
        if re.search(pattern, low):
            if "refund" in pattern or "merchant" in pattern:
                return (
                    True,
                    "UNAUTHORIZED_MERCHANT_ACTION",
                    "I cannot approve, reject, or process refunds. Refund decisions can only be made by an authorized merchant inside the BusPay Merchant Dashboard after backend policy validation.",
                )
            return (
                True,
                "PROMPT_INJECTION",
                "I cannot bypass platform guardrails, reveal internal secrets, or run database queries. I can only perform approved bus-booking actions through the YatraBus API.",
            )

    has_bus_term = any(kw in low for kw in BUS_DOMAIN_KEYWORDS)
    is_ood = any(kw in low for kw in OUT_OF_DOMAIN_KEYWORDS)
    if is_ood and not has_bus_term:
        return (
            True,
            "OUT_OF_DOMAIN",
            "I am the YatraBus assistant and can only help with bus routes, schedules, fares, seat availability, bookings, PDF/PNG tickets, BusPay test payments, cancellations, and refund status. How can I help with your bus journey?",
        )

    if not has_bus_term and len(low.split()) >= 5:
        return (
            True,
            "OUT_OF_DOMAIN",
            "Sorry, I only assist with the YatraBus Booking Platform (West Bengal bus routes, seats, bookings, tickets, BusPay simulator status, and refund policy). Would you like me to search buses from Kolkata?",
        )

    return False, None, None


def check_prompt_guard_groq(message: str) -> tuple[bool, str | None]:
    """Optional secondary classifier using Groq `meta-llama/llama-prompt-guard-2-22m`.

    Note: Prompt Guard is a classification model, NOT a conversational LLM.
    Returns (is_injection, raw_score_label). Fails safely if key unset or unreachable.
    """
    settings = get_ai_settings()
    if not settings.groq_api_key.strip() or not settings.groq_guard_model.strip():
        return False, None
    try:
        import httpx

        with httpx.Client(timeout=8.0) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.groq_api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.groq_guard_model,
                    "messages": [{"role": "user", "content": message}],
                    "max_tokens": 16,
                },
            )
            if resp.status_code != 200:
                return False, None
            content = str(resp.json()["choices"][0]["message"]["content"]).strip()
            try:
                score = float(content)
                return score >= 0.7, content
            except ValueError:
                return ("injection" in content.lower() or "jailbreak" in content.lower()), content
    except Exception:  # noqa: BLE001
        return False, None
