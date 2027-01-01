"""Agentic-AI FastAPI server exposing /health and /api/v1/chat."""

from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import get_ai_settings
from app.graphs.booking_graph import assistant_graph, stream_assistant_events

settings = get_ai_settings()
app = FastAPI(
    title="YatraBus AI Bus Booking Assistant",
    version="1.0.0",
    description="Domain-specific LangGraph + Groq assistant restricted to approved FastAPI tools.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: str | None = None
    pending_action: dict[str, Any] | None = None
    confirm_pending_action: bool = False


class ChatResponse(BaseModel):
    session_id: str
    reply: str
    mode: str
    intent: str | None = None
    guardrail_blocked: bool = False
    guardrail_reason: str | None = None
    tool_used: str | None = None
    tool_result: dict[str, Any] | list[Any] | None = None
    pending_action: dict[str, Any] | None = None
    suggested_actions: list[dict[str, str]] = []


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "bus-booking-agentic-ai",
        "groq_configured": bool(settings.groq_api_key.strip()),
    }


@app.post("/api/v1/chat", response_model=ChatResponse)
def chat(
    body: ChatRequest,
    authorization: str | None = Header(default=None),
):
    session_id = body.session_id or f"ai-{uuid4().hex[:12]}"
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    result = assistant_graph.invoke(
        {
            "session_id": session_id,
            "user_message": body.message,
            "auth_token": token,
            "pending_action": body.pending_action,
            "confirm_pending_action": body.confirm_pending_action,
        }
    )
    return ChatResponse(
        session_id=session_id,
        reply=result.get("response_text", ""),
        mode=result.get("mode", "fallback"),
        intent=result.get("intent"),
        guardrail_blocked=bool(result.get("guardrail_blocked", False)),
        guardrail_reason=result.get("guardrail_reason"),
        tool_used=result.get("last_tool_name"),
        tool_result=result.get("last_tool_result"),
        pending_action=result.get("pending_action"),
        suggested_actions=result.get("suggested_actions", []),
    )


@app.post("/api/v1/chat/stream")
def chat_stream(
    body: ChatRequest,
    authorization: str | None = Header(default=None),
):
    session_id = body.session_id or f"ai-{uuid4().hex[:12]}"
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    initial_state = {
        "session_id": session_id,
        "user_message": body.message,
        "auth_token": token,
        "pending_action": body.pending_action,
        "confirm_pending_action": body.confirm_pending_action,
    }

    def event_gen():
        for event in stream_assistant_events(initial_state):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
