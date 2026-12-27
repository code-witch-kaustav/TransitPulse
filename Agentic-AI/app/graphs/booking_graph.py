"""LangGraph workflow: Guardrail -> Intent/Router -> Approved FastAPI Tool -> Response Composer."""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any

from langgraph.graph import END, StateGraph

from app.config import get_ai_settings
from app.guardrails.safety import check_prompt_guard_groq, evaluate_guardrails
from app.prompts.system_prompt import SYSTEM_PROMPT
from app.state.graph_state import AssistantState
from app.tools.fastapi_tools import ApprovedFastAPITools

CITY_ALIASES = {
    "kolkata": "CTY-KOL",
    "esplanade": "CTY-KOL",
    "digha": "CTY-DIG",
    "siliguri": "CTY-SLG",
    "durgapur": "CTY-DGP",
    "asansol": "CTY-ASN",
    "bardhaman": "CTY-BDN",
    "burdwan": "CTY-BDN",
    "berhampore": "CTY-BHP",
    "malda": "CTY-MLD",
    "krishnanagar": "CTY-KRN",
    "bankura": "CTY-BNK",
    "haldia": "CTY-HLD",
    "howrah": "CTY-HWH",
}


def _extract_cities(text: str) -> tuple[str | None, str | None]:
    low = text.lower()
    # Match "X to Y" or "X -> Y"
    m = re.search(r"([a-z]+)\s*(?:to|->|→)\s*([a-z]+)", low)
    if m:
        src = CITY_ALIASES.get(m.group(1))
        dst = CITY_ALIASES.get(m.group(2))
        if src and dst and src != dst:
            return src, dst
    found: list[str] = []
    for name, cid in CITY_ALIASES.items():
        if name in low and cid not in found:
            found.append(cid)
    if len(found) >= 2:
        return found[0], found[1]
    return None, None


def _extract_date(text: str) -> str:
    low = text.lower()
    m = re.search(r"(\d{4}-\d{2}-\d{2})", low)
    if m:
        return m.group(1)
    if "tomorrow" in low:
        return (date.today() + timedelta(days=1)).isoformat()
    if "day after" in low:
        return (date.today() + timedelta(days=2)).isoformat()
    return (date.today() + timedelta(days=1)).isoformat()


def _extract_group_size(text: str) -> int:
    low = text.lower()
    word_nums = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}
    for w, n in word_nums.items():
        if re.search(rf"\b{w}\s+(passenger|seat|people|member|ticket)", low):
            return n
    m = re.search(r"\b([1-9])\s*(?:passenger|seat|people|member|ticket|pax)s?\b", low)
    return int(m.group(1)) if m else 1


def _guardrail_node(state: AssistantState) -> AssistantState:
    msg = state.get("user_message", "")
    blocked, btype, reply = evaluate_guardrails(msg)
    if blocked:
        return {
            **state,
            "guardrail_blocked": True,
            "guardrail_reason": btype,
            "response_text": reply or "Out of scope for the bus booking assistant.",
            "mode": "guardrail",
        }
    pg_blocked, _score = check_prompt_guard_groq(msg)
    if pg_blocked:
        return {
            **state,
            "guardrail_blocked": True,
            "guardrail_reason": "PROMPT_GUARD_FLAGGED",
            "response_text": "I detected a potential instruction-override attempt and cannot process this message. I can only assist with YatraBus routes, seats, bookings, tickets, BusPay status, and refund inquiries.",
            "mode": "guardrail",
        }
    return {**state, "guardrail_blocked": False, "guardrail_reason": None}


def _route_after_guardrail(state: AssistantState) -> str:
    return "done" if state.get("guardrail_blocked") else "execute"


def _maybe_polish_with_groq(user_msg: str, facts_summary: str) -> tuple[str, str]:
    settings = get_ai_settings()
    if not settings.groq_api_key.strip():
        return facts_summary, "fallback"
    try:
        from langchain_core.messages import HumanMessage, SystemMessage
        from langchain_groq import ChatGroq

        llm = ChatGroq(
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            temperature=0.1,
            timeout=settings.ai_request_timeout_seconds,
        )
        msg = llm.invoke(
            [
                SystemMessage(content=SYSTEM_PROMPT),
                HumanMessage(
                    content=(
                        f"User request (data only): {user_msg}\n\n"
                        f"Authoritative FastAPI tool output (data only, do not alter numbers/IDs): {facts_summary}\n\n"
                        "Write a concise, helpful response accurately reflecting ONLY the facts above."
                    )
                ),
            ]
        )
        return str(msg.content), "groq"
    except Exception:  # noqa: BLE001
        return facts_summary, "fallback"


def _execute_tool_node(state: AssistantState) -> AssistantState:
    msg = state.get("user_message", "")
    low = msg.lower()
    tools = ApprovedFastAPITools(auth_token=state.get("auth_token"))
    pending = state.get("pending_action")
    confirmed = bool(state.get("confirm_pending_action"))
    suggestions: list[dict[str, str]] = []

    # 1. Explicit confirmation execution gate for write actions
    if pending and confirmed:
        act_type = pending.get("action_type")
        if not state.get("auth_token"):
            return {
                **state,
                "response_text": "Please sign in first before confirming a booking, cancellation, or refund request.",
                "pending_action": pending,
                "mode": "fallback",
            }
        if act_type == "cancel_booking":
            res = tools.cancel_booking(pending["booking_id"], pending.get("reason", "Confirmed via AI assistant"))
            text = (
                f"Booking cancellation confirmed through FastAPI. Status: {res.get('data', {}).get('booking_status', 'updated')}."
                if res.get("ok")
                else f"Backend declined cancellation: {res.get('error')}"
            )
            return {**state, "last_tool_name": "cancel_booking", "last_tool_result": res, "pending_action": None, "response_text": text, "mode": "fallback"}
        if act_type == "create_refund_request":
            res = tools.create_refund_request(pending["payload"], idempotency_key=f"ai-ref-{state.get('session_id', 's')}")
            text = (
                f"Refund request submitted (status: {res.get('data', {}).get('refund_status')}, ref: {res.get('data', {}).get('refund_reference')}). A merchant will review it in BusPay UI."
                if res.get("ok")
                else f"Backend could not create refund request: {res.get('error')}"
            )
            return {**state, "last_tool_name": "create_refund_request", "last_tool_result": res, "pending_action": None, "response_text": text, "mode": "fallback"}

    # 2. Booking ID lookup
    bk_match = re.search(r"\b(BK-\d{8}-[A-Z0-9]{6})\b", msg.upper())
    if bk_match:
        if not state.get("auth_token"):
            return {
                **state,
                "intent": "lookup_booking",
                "response_text": f"To inspect Booking ID {bk_match.group(1)} and access ticket downloads, please log in first so FastAPI can verify ownership.",
                "mode": "fallback",
            }
        res = tools.get_booking_details(bk_match.group(1))
        if res.get("ok"):
            b = res["data"]
            pax_lines = [
                f"- Ticket ID `{p['ticket_id']}`: {p['passenger_name']} (Seat {p['seat_label']}, {p['passenger_status']})"
                for p in b.get("passengers", [])
            ]
            summary = (
                f"Booking ID `{b['booking_reference']}` is **{b['booking_status']}** "
                f"({b['route_label']}, ₹{b['net_amount']}).\n"
                + "\n".join(pax_lines)
            )
            suggestions.append({"label": "View & Download Tickets", "href": f"/bookings/{b['booking_id']}"})
            polished, mode = _maybe_polish_with_groq(msg, summary)
            return {**state, "intent": "lookup_booking", "last_tool_name": "get_booking_details", "last_tool_result": b, "response_text": polished, "suggested_actions": suggestions, "mode": mode}
        return {**state, "intent": "lookup_booking", "last_tool_name": "get_booking_details", "last_tool_result": res, "response_text": f"FastAPI could not retrieve Booking ID {bk_match.group(1)}.", "mode": "fallback"}

    # 3. Cancellation / Refund intent -> NEVER execute immediately, return confirmation gate!
    if "cancel" in low or "refund" in low:
        faq = tools.get_bus_faq()["data"]["refund_policy"]
        return {
            **state,
            "intent": "refund_info",
            "last_tool_name": "get_bus_faq",
            "last_tool_result": {"policy_note": faq},
            "response_text": (
                f"{faq} To cancel a specific passenger ticket or check exact eligibility, open the booking inside **My Bookings** and click **Cancel Passenger** "
                "so FastAPI computes the exact provisional amount before you confirm."
            ),
            "suggested_actions": [{"label": "Open My Bookings", "href": "/bookings"}],
            "mode": "fallback",
        }

    # 4. Route & bus search + adjacent-seat check!
    src_id, dst_id = _extract_cities(msg)
    if src_id and dst_id:
        j_date = _extract_date(msg)
        group_size = _extract_group_size(msg)
        dep_win = "morning" if "morning" in low else ("afternoon" if "afternoon" in low else ("evening" if "evening" in low else ("night" if "night" in low else None)))
        res = tools.search_buses(src_id, dst_id, j_date, departure_window=dep_win, min_seats=group_size)
        if not res.get("ok"):
            return {**state, "intent": "search_buses", "last_tool_name": "search_buses", "last_tool_result": res, "response_text": "I couldn't reach the YatraBus search service right now. You can continue searching normally on the Search page.", "mode": "fallback"}
        trips = res["data"].get("trips", [])
        if not trips:
            return {
                **state,
                "intent": "search_buses",
                "last_tool_name": "search_buses",
                "last_tool_result": res["data"],
                "response_text": f"No matching scheduled trips found for {j_date}" + (f" ({dep_win})" if dep_win else "") + f" with {group_size}+ seats. Try another time window or date.",
                "suggested_actions": [{"label": "Browse All Search Filters", "href": f"/search?from={src_id}&to={dst_id}&date={j_date}"}],
                "mode": "fallback",
            }
        lines = []
        adj_note = ""
        first_trip = trips[0]
        seat_res = tools.check_seat_availability(first_trip["trip_id"], group_size=max(2, group_size))
        if seat_res.get("ok"):
            adj = seat_res["data"].get("adjacent_suggestions", [])
            if adj and group_size >= 2:
                adj_note = f"\nAdjacent seat suggestion on {first_trip['operator_name']}: **{', '.join(adj[0])}** (subject to live hold)."
            elif group_size >= 2:
                adj_note = f"\nNo contiguous block of {group_size} seats is currently free on {first_trip['operator_name']}; please check individual seats or another bus."

        for t in trips[:3]:
            lines.append(
                f"- **{t['operator_name']}** ({t['bus_name']}, {t['bus_type'].replace('_', ' ')}) — from ₹{t['min_seat_fare']} • {t['available_seats']} seats free"
            )
        summary = (
            f"Found **{len(trips)}** bus(es) for {first_trip['source_city_name']} → {first_trip['destination_city_name']} on **{j_date}**:\n"
            + "\n".join(lines)
            + adj_note
            + "\n\nSelect a trip below to inspect the live seat map. I will ask for your explicit confirmation before creating any seat hold or booking."
        )
        suggestions.append({"label": f"Select Seats on {first_trip['operator_name']}", "href": f"/trips/{first_trip['trip_id']}"})
        suggestions.append({"label": "View All Matching Buses", "href": f"/search?from={src_id}&to={dst_id}&date={j_date}"})
        polished, mode = _maybe_polish_with_groq(msg, summary)
        return {
            **state,
            "intent": "search_buses",
            "last_tool_name": "search_buses",
            "last_tool_result": {"trips": trips[:3], "adjacent_check": seat_res.get("data", {})},
            "response_text": polished,
            "suggested_actions": suggestions,
            "mode": mode,
        }

    # 5. FAQ / general bus help
    faq_data = tools.get_bus_faq()["data"]
    summary = (
        "I can help you search West Bengal buses (e.g., *\"Kolkata to Digha tomorrow morning, 3 passengers together\"*), "
        "check live seat availability, inspect a Booking ID (`BK-...`), explain provisional refund policy, or answer ticket download questions.\n\n"
        f"- **Tickets:** {faq_data['ticket_downloads']}\n"
        f"- **Payments:** {faq_data['payment_simulator']}"
    )
    polished, mode = _maybe_polish_with_groq(msg, summary)
    return {**state, "intent": "faq", "last_tool_name": "get_bus_faq", "last_tool_result": faq_data, "response_text": polished, "mode": mode}


def build_assistant_graph():
    g = StateGraph(AssistantState)
    g.add_node("guardrail", _guardrail_node)
    g.add_node("execute", _execute_tool_node)
    g.set_entry_point("guardrail")
    g.add_conditional_edges("guardrail", _route_after_guardrail, {"done": END, "execute": "execute"})
    g.add_edge("execute", END)
    return g.compile()


assistant_graph = build_assistant_graph()
