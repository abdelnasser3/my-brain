import logging

import httpx

from app.config import settings

log = logging.getLogger(__name__)
API = "https://api.pushover.net/1/messages.json"


def pushover_enabled() -> bool:
    return bool(settings.pushover_token and settings.pushover_user)


def send_pushover(message: str, title: str = "My Brain", priority: int = 0, url: str | None = None) -> bool:
    """Send a push notification. Returns True on success; never raises."""
    if not pushover_enabled():
        log.warning("Pushover not configured; would send: %s - %s", title, message)
        return False
    data = {
        "token": settings.pushover_token,
        "user": settings.pushover_user,
        "title": title[:250],
        "message": message[:1024] or title,
        "priority": priority,
    }
    if url:
        data["url"] = url
    try:
        resp = httpx.post(API, data=data, timeout=15)
        if resp.status_code != 200:
            log.error("Pushover error %s: %s", resp.status_code, resp.text)
            return False
        return True
    except httpx.HTTPError as exc:
        log.error("Pushover request failed: %s", exc)
        return False
