"""ntfy.sh push notifications (free, no account). Anyone who knows the topic name can read it,
so use a long random topic (see DEPLOY.md)."""
import logging

import httpx

from app.config import settings

log = logging.getLogger(__name__)


def ntfy_enabled() -> bool:
    return bool(settings.ntfy_topic)


def send_ntfy(message: str, title: str = "My Brain", priority: int = 3, tags: list[str] | None = None,
              click: str | None = None) -> bool:
    """Publish via JSON so Arabic titles work. Returns True on success; never raises."""
    if not ntfy_enabled():
        return False
    payload: dict = {
        "topic": settings.ntfy_topic,
        "title": title[:250],
        "message": (message or title)[:4000],
        "priority": max(1, min(5, priority)),
    }
    if tags:
        payload["tags"] = tags
    if click or settings.app_url:
        payload["click"] = click or settings.app_url
    headers = {"Authorization": f"Bearer {settings.ntfy_token}"} if settings.ntfy_token else {}
    try:
        resp = httpx.post(settings.ntfy_server.rstrip("/") + "/", json=payload, headers=headers, timeout=15)
        if resp.status_code >= 300:
            log.error("ntfy error %s: %s", resp.status_code, resp.text[:300])
            return False
        return True
    except httpx.HTTPError as exc:
        log.error("ntfy request failed: %s", exc)
        return False
