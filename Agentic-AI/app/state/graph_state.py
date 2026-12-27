"""LangGraph state schema."""

from __future__ import annotations

from typing import Any, TypedDict


class AssistantState(TypedDict, total=False):
    session_id: str
    user_message: str
    auth_token: str | None
    user_role: str | None
    intent: str
    guardrail_blocked: bool
    guardrail_reason: str | None
    pending_action: dict[str, Any] | None
    confirm_pending_action: bool
    last_tool_name: str | None
    last_tool_result: dict[str, Any] | list[Any] | None
    response_text: str
    suggested_actions: list[dict[str, str]]
    mode: str  # "groq" | "fallback" | "guardrail"
