"""Thin Groq wrapper: primary model with automatic fallback on rate limits / tool errors."""
import logging
from typing import Any

from app.config import settings

log = logging.getLogger(__name__)


class LLMUnavailable(Exception):
    """Raised when no model could answer (missing key, rate limits, network)."""


_client = None


def get_client():
    global _client
    if not settings.groq_api_key:
        raise LLMUnavailable("GROQ_API_KEY is not set")
    if _client is None:
        from groq import Groq

        _client = Groq(api_key=settings.groq_api_key, timeout=60, max_retries=1)
    return _client


def _models() -> list[str]:
    models = [settings.groq_model]
    if settings.groq_fallback_model and settings.groq_fallback_model != settings.groq_model:
        models.append(settings.groq_fallback_model)
    return models


def _extra(model: str) -> dict[str, Any]:
    if model.startswith("openai/gpt-oss"):
        return {"reasoning_effort": "low", "include_reasoning": False}
    if model.startswith("qwen/qwen3"):
        return {"reasoning_effort": "none"}
    return {}


def chat(messages: list[dict], tools: list[dict] | None = None, temperature: float = 0.3):
    """Return the first choice's message. Tries the fallback model on 429 / tool-call failures."""
    from groq import APIConnectionError, APIStatusError, RateLimitError

    client = get_client()
    last_error: Exception | None = None
    for model in _models():
        try:
            kwargs: dict[str, Any] = {"model": model, "messages": messages, "temperature": temperature}
            if tools:
                kwargs["tools"] = tools
                kwargs["tool_choice"] = "auto"
            kwargs.update(_extra(model))
            resp = client.chat.completions.create(**kwargs)
            return resp.choices[0].message
        except RateLimitError as exc:
            log.warning("Rate limited on %s", model)
            last_error = exc
        except APIStatusError as exc:
            log.warning("Groq error on %s: %s %s", model, exc.status_code, exc.message)
            last_error = exc
            if exc.status_code not in (400, 404, 413, 498, 500, 502, 503):
                break
        except APIConnectionError as exc:
            last_error = exc
    if last_error is not None and getattr(last_error, "status_code", None) == 429:
        raise LLMUnavailable("rate_limited")
    raise LLMUnavailable(str(last_error) if last_error else "unknown error")


def simple_completion(prompt: str, temperature: float = 0.4) -> str:
    msg = chat([{"role": "user", "content": prompt}], temperature=temperature)
    return (msg.content or "").strip()
