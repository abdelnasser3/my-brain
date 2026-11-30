"""Send a push to every configured channel (ntfy and/or Pushover)."""
import logging

from app.notify.ntfy import ntfy_enabled, send_ntfy
from app.notify.pushover import pushover_enabled, send_pushover

log = logging.getLogger(__name__)


def push_channels() -> list[str]:
    return [name for name, on in (("ntfy", ntfy_enabled()), ("pushover", pushover_enabled())) if on]


def push_enabled() -> bool:
    return bool(push_channels())


def send_push(message: str, title: str = "My Brain", urgent: bool = False, tags: list[str] | None = None) -> bool:
    """True if at least one channel delivered. Logs instead of sending when nothing is configured."""
    if not push_enabled():
        log.warning("No push channel configured; would send: %s - %s", title, message)
        return False
    results = []
    if ntfy_enabled():
        results.append(send_ntfy(message, title, priority=4 if urgent else 3, tags=tags))
    if pushover_enabled():
        results.append(send_pushover(message, title, priority=1 if urgent else 0))
    return any(results)
