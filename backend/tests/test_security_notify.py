from datetime import datetime, timezone

import pytest

from app.config import settings
from app.core.timeutil import TZ
from app.jobs.tick import tick
from app.schemas import ReminderCreate
from app.services import reminders


def test_login_rate_limited():
    from fastapi.testclient import TestClient

    from app.main import app

    c = TestClient(app)
    for _ in range(5):
        assert c.post("/api/auth/login", json={"password": "bad"}).status_code == 401
    r = c.post("/api/auth/login", json={"password": "test-pass"})
    assert r.status_code == 429  # even the right password waits once the IP is blocked
    other = c.post("/api/auth/login", json={"password": "test-pass"}, headers={"X-Forwarded-For": "9.9.9.9"})
    assert other.status_code == 200


def test_production_refuses_weak_secrets(monkeypatch):
    from app.main import check_production_secrets

    monkeypatch.setattr(settings, "scheduler_mode", "external")
    monkeypatch.setattr(settings, "app_password", "short")
    with pytest.raises(RuntimeError, match="APP_PASSWORD"):
        check_production_secrets()
    monkeypatch.setattr(settings, "app_password", "a-long-enough-password")
    monkeypatch.setattr(settings, "jwt_secret", "x" * 40)
    monkeypatch.setattr(settings, "cron_secret", "y" * 40)
    check_production_secrets()


def test_reminder_goes_to_ntfy_as_json(db, monkeypatch):
    import app.notify.ntfy as ntfy

    sent = []

    class Resp:
        status_code = 200
        text = ""

    def fake_post(url, json=None, headers=None, timeout=None):
        sent.append((url, json, headers))
        return Resp()

    monkeypatch.setattr(settings, "ntfy_topic", "mybrain-secret-topic")
    monkeypatch.setattr(settings, "ntfy_token", "")
    monkeypatch.setattr(ntfy.httpx, "post", fake_post)

    r = reminders.create_reminder(db, ReminderCreate(title="ذاكر Odoo", remind_at=datetime(2026, 11, 26, 20, 0)))
    res = tick(db, datetime(2026, 11, 26, 20, 5, tzinfo=TZ).astimezone(timezone.utc))
    assert res["reminders_sent"] == [r.id]
    url, payload, headers = sent[0]
    assert url == "https://ntfy.sh/"
    assert payload["topic"] == "mybrain-secret-topic"
    assert payload["title"] == "⏰ ذاكر Odoo" and payload["priority"] == 4
    assert headers == {}


def test_failed_push_is_retried_next_tick(db, monkeypatch):
    import app.notify.ntfy as ntfy

    class Resp:
        status_code = 500
        text = "down"

    monkeypatch.setattr(settings, "ntfy_topic", "t")
    monkeypatch.setattr(ntfy.httpx, "post", lambda *a, **k: Resp())
    reminders.create_reminder(db, ReminderCreate(title="x", remind_at=datetime(2026, 11, 26, 20, 0)))
    res = tick(db, datetime(2026, 11, 26, 20, 5, tzinfo=TZ).astimezone(timezone.utc))
    assert res["reminders_sent"] == []  # stays pending, will retry
