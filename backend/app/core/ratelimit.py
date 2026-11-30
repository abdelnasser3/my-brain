"""Tiny in-memory limiter for failed logins (single server instance is enough here)."""
import time
from collections import defaultdict, deque

WINDOW = 15 * 60          # seconds
PER_IP = 5                # failed attempts per IP per window
GLOBAL = 30               # failed attempts from everyone per window (slows distributed guessing)

_fails: dict[str, deque] = defaultdict(deque)
_all: deque = deque()


def _trim(q: deque, now: float) -> None:
    while q and now - q[0] > WINDOW:
        q.popleft()


def blocked(ip: str) -> int:
    """Seconds until this IP may try again (0 = allowed)."""
    now = time.time()
    q = _fails[ip]
    _trim(q, now)
    _trim(_all, now)
    if len(q) >= PER_IP:
        return int(WINDOW - (now - q[0])) + 1
    if len(_all) >= GLOBAL:
        return int(WINDOW - (now - _all[0])) + 1
    return 0


def record_failure(ip: str) -> None:
    now = time.time()
    _fails[ip].append(now)
    _all.append(now)


def reset(ip: str) -> None:
    _fails.pop(ip, None)


def clear_all() -> None:
    _fails.clear()
    _all.clear()
