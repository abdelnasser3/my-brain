"""Chat loop: system prompt + history -> LLM -> execute tool calls -> repeat -> final reply."""
import json
import logging
import re
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai import llm
from app.ai.prompts import build_system_prompt
from app.ai.tools import definitions  # noqa: F401  (registers tools)
from app.ai.tools.base import REGISTRY, ToolResult, all_schemas
from app.core.timeutil import utcnow
from app.models import ActionLog, ChatMessage, Conversation
from app.schemas import ActionOut, ChatResponse
from app.services.common import NotFound

log = logging.getLogger(__name__)

MAX_ROUNDS = 6
HISTORY = 16
ARABIC = re.compile(r"[؀-ۿ]")

MESSAGES = {
    "rate_limited": {
        "en": "The free AI limit was reached for the moment. Please try again in a minute.",
        "ar": "الـ AI وصل للحد المجاني دلوقتي. جرّب تاني كمان دقيقة.",
    },
    "unavailable": {
        "en": "I couldn't reach the AI service right now. Your data is safe; please try again shortly.",
        "ar": "مش قادر أوصل لخدمة الـ AI دلوقتي. بياناتك سليمة، جرّب تاني بعد شوية.",
    },
    "no_key": {
        "en": "The AI is not configured yet: set GROQ_API_KEY in the backend .env file.",
        "ar": "الـ AI لسه مش متظبط: حط GROQ_API_KEY في ملف ‎.env‎ بتاع الباك إند.",
    },
    "too_long": {
        "en": "I did several steps but couldn't finish. Here's what I completed — tell me how to continue.",
        "ar": "عملت كذا خطوة بس معرفتش أكمّل. ده اللي خلص — قولّي أكمّل إزاي.",
    },
}


def _jsonable(x: Any) -> Any:
    return json.loads(json.dumps(x, default=str, ensure_ascii=False))


def execute_tool(db: Session, name: str, raw_args: str | dict | None) -> tuple[dict, ToolResult | None]:
    """Run one tool call. Returns (payload for the model, result or None on error)."""
    tool = REGISTRY.get(name)
    if tool is None:
        return {"ok": False, "error": f"Unknown tool {name}"}, None
    try:
        args = raw_args if isinstance(raw_args, dict) else json.loads(raw_args or "{}")
    except json.JSONDecodeError:
        return {"ok": False, "error": "Arguments were not valid JSON"}, None
    try:
        parsed = tool.args.model_validate(args)
    except ValidationError as exc:
        problems = "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors())
        return {"ok": False, "error": f"Invalid or missing fields: {problems}",
                "instruction": "Ask the user for the missing information if you can't infer it."}, None
    try:
        result = tool.handler(db, parsed)
    except NotFound as exc:
        db.rollback()
        return {"ok": False, "error": str(exc), "instruction": "Search/list to find the right id."}, None
    except (ValueError, ValidationError) as exc:
        db.rollback()
        return {"ok": False, "error": str(exc)}, None
    except Exception as exc:  # pragma: no cover
        db.rollback()
        log.exception("Tool %s failed", name)
        return {"ok": False, "error": f"Internal error: {exc.__class__.__name__}"}, None
    return {"ok": True, "result": _jsonable(result.data)}, result


def _history(db: Session, conv_id: int) -> list[dict]:
    rows = list(db.scalars(
        select(ChatMessage).where(ChatMessage.conversation_id == conv_id)
        .order_by(ChatMessage.id.desc()).limit(HISTORY)
    ))[::-1]
    out = []
    for m in rows:
        content = m.content
        if m.role == "assistant" and m.actions:
            done = "; ".join(f"{a['summary']} [{a.get('entity_type')} id {a.get('entity_ids')}]"
                             for a in m.actions if a.get("summary"))
            if done:
                content = f"{content}\n\n(Actions completed: {done})"
        out.append({"role": m.role, "content": content})
    return out


def _assistant_dict(msg) -> dict:
    d: dict[str, Any] = {"role": "assistant", "content": msg.content or ""}
    if msg.tool_calls:
        d["tool_calls"] = [
            {"id": tc.id, "type": "function",
             "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"}}
            for tc in msg.tool_calls
        ]
    return d


def run_chat(db: Session, message: str, conversation_id: int | None = None,
             language: str | None = None) -> ChatResponse:
    lang = "ar" if ARABIC.search(message) else (language or "en")

    conv = db.get(Conversation, conversation_id) if conversation_id else None
    if conv is None:
        conv = Conversation(title=message.strip().replace("\n", " ")[:60] or "New chat")
        db.add(conv)
        db.commit()

    messages = [{"role": "system", "content": build_system_prompt(db)}]
    messages += _history(db, conv.id)
    messages.append({"role": "user", "content": message})

    db.add(ChatMessage(conversation_id=conv.id, role="user", content=message))
    db.commit()

    actions: list[ActionOut] = []
    reply = ""
    try:
        tools = all_schemas()
        for _ in range(MAX_ROUNDS):
            msg = llm.chat(messages, tools)
            if not msg.tool_calls:
                reply = (msg.content or "").strip()
                break
            messages.append(_assistant_dict(msg))
            for tc in msg.tool_calls:
                payload, result = execute_tool(db, tc.function.name, tc.function.arguments)
                messages.append({"role": "tool", "tool_call_id": tc.id,
                                 "content": json.dumps(payload, ensure_ascii=False, default=str)[:12000]})
                if result and result.summary:
                    entry = ActionLog(
                        tool=tc.function.name, args=_jsonable(json.loads(tc.function.arguments or "{}")),
                        summary=result.summary, entity_type=result.entity_type, entity_ids=result.entity_ids,
                        undoable=result.undoable,
                    )
                    db.add(entry)
                    db.commit()
                    actions.append(ActionOut(id=entry.id, tool=entry.tool, summary=entry.summary,
                                             entity_type=entry.entity_type, entity_ids=entry.entity_ids,
                                             undoable=entry.undoable))
        else:
            reply = MESSAGES["too_long"][lang]
    except llm.LLMUnavailable as exc:
        key = "no_key" if "GROQ_API_KEY" in str(exc) else ("rate_limited" if str(exc) == "rate_limited" else "unavailable")
        reply = MESSAGES[key][lang]

    if not reply:
        reply = "✓" if actions else MESSAGES["unavailable"][lang]

    db.add(ChatMessage(conversation_id=conv.id, role="assistant", content=reply,
                       actions=[a.model_dump() for a in actions]))
    conv.updated_at = utcnow()
    db.commit()
    return ChatResponse(conversation_id=conv.id, reply=reply, actions=actions)
