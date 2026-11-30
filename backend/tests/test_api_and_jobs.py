from datetime import datetime, timezone

from app.core.timeutil import TZ
from app.jobs.tick import tick
from app.models import JobRun, Reminder, Report
from app.schemas import ReminderCreate
from app.services import reminders


def test_auth_required(client):
    from fastapi.testclient import TestClient

    from app.main import app

    anon = TestClient(app)
    assert anon.get("/api/dashboard").status_code == 401
    assert anon.post("/api/auth/login", json={"password": "nope"}).status_code == 401
    assert anon.get("/api/health").json() == {"status": "ok"}
    assert anon.post("/api/cron/tick").status_code == 401


def test_crud_and_dashboard(client):
    r = client.post("/api/finance/transactions", json={"type": "expense", "amount": 350, "description": "Uber", "category": "Transport"})
    assert r.status_code == 200, r.text
    assert r.json()["currency"] == "EGP"
    client.post("/api/plans", json={"title": "Big", "sub_plans": [{"title": "a"}, {"title": "b"}]})
    client.post("/api/notes", json={"content": "idea", "kind": "idea"})
    client.post("/api/wishlist", json={"name": "Laptop", "price": 45000})
    client.post("/api/courses", json={"title": "Odoo", "status": "in_progress", "progress": 30})
    d = client.get("/api/dashboard").json()
    assert d["finance"]["month"]["expense"] == 350
    assert d["plans"][0]["title"] == "Big"
    assert d["courses"][0]["title"] == "Odoo"
    assert client.get("/api/search", params={"q": "lap"}).json()["wishlist"][0]["name"] == "Laptop"
    assert client.delete("/api/notes/999").status_code == 404


def test_export_import_roundtrip(client):
    client.post("/api/finance/transactions", json={"type": "income", "amount": 100, "description": "x"})
    client.post("/api/reminders", json={"title": "r", "remind_at": "2026-12-01T10:00"})
    dump = client.get("/api/export").json()
    client.post("/api/finance/transactions", json={"type": "income", "amount": 5, "description": "later"})
    res = client.post("/api/import", json=dump).json()
    assert res["imported"]["transactions"] == 1
    assert len(client.get("/api/finance/transactions").json()) == 1
    assert client.get("/api/reminders").json()[0]["title"] == "r"


def test_cron_endpoint(client):
    r = client.post("/api/cron/tick", headers={"X-Cron-Secret": "cron-test"})
    assert r.status_code == 200 and "reminders_sent" in r.json()


def test_tick_sends_and_reports_once(db):
    rem = reminders.create_reminder(db, ReminderCreate(title="x", remind_at=datetime(2026, 11, 27, 20, 0)))
    friday_night = datetime(2026, 11, 27, 21, 30, tzinfo=TZ).astimezone(timezone.utc)
    res = tick(db, friday_night)
    assert res["reminders_sent"] == [rem.id]
    assert res["weekly_report"] is not None
    assert db.get(Reminder, rem.id).status == "sent"
    rep = db.get(Report, res["weekly_report"])
    assert rep.period_start.isoformat() == "2026-11-21" and rep.period_end.isoformat() == "2026-11-27"
    again = tick(db, friday_night)
    assert again["reminders_sent"] == [] and again["weekly_report"] is None


def test_monthly_report_on_first(db):
    first = datetime(2026, 12, 1, 9, 5, tzinfo=TZ).astimezone(timezone.utc)
    res = tick(db, first)
    rep = db.get(Report, res["monthly_report"])
    assert rep.period == "monthly" and rep.period_start.isoformat() == "2026-11-01"
    assert db.get(JobRun, "monthly:2026-11")
