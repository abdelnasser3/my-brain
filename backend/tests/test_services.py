from datetime import date, datetime, time, timedelta, timezone

from app.core.timeutil import TZ, period_range, week_start
from app.models import Reminder
from app.schemas import (
    ActivityCreate, PlanCreate, PlanUpdate, ReminderCreate, TransactionCreate,
)
from app.services import finance, plans, reminders, schedule
from app.services.common import set_setting


def test_week_starts_saturday():
    assert week_start(date(2026, 11, 25)) == date(2026, 11, 21)  # Wed -> Sat
    assert week_start(date(2026, 11, 21)) == date(2026, 11, 21)
    assert week_start(date(2026, 11, 27)) == date(2026, 11, 21)  # Fri still same week


def test_period_last_month():
    assert period_range("last_month", date(2026, 3, 15)) == (date(2026, 2, 1), date(2026, 2, 28))


def test_finance_totals_and_categories(db):
    d = date(2026, 11, 10)
    finance.create_transaction(db, TransactionCreate(type="expense", amount=350, description="Uber", category="transport", occurred_on=d))
    finance.create_transaction(db, TransactionCreate(type="expense", amount=150.5, description="Lunch", category="أكل", occurred_on=d))
    finance.create_transaction(db, TransactionCreate(type="income", amount=20000, description="Salary", category="Salary", occurred_on=d))
    finance.create_transaction(db, TransactionCreate(type="expense", amount=10, currency="usd", description="Netflix", occurred_on=d))
    s = finance.summary(db, date(2026, 11, 1), date(2026, 11, 30))
    egp = s["totals_by_currency"]["EGP"]
    assert egp["expense"] == 500.5 and egp["income"] == 20000 and egp["net"] == 19499.5
    assert s["totals_by_currency"]["USD"]["expense"] == 10
    assert s["total_in_main_currency"]["excluded_currencies"] == ["USD"]
    cats = {c["category"] for c in s["expenses_by_category"]}
    assert {"Transport", "Food", "Other"} <= cats

    set_setting(db, "exchange_rates", {"USD": 50})
    s = finance.summary(db, date(2026, 11, 1), date(2026, 11, 30))
    assert s["total_in_main_currency"]["expense"] == 1000.5


def test_plan_progress_rolls_up(db):
    p = plans.create_plan(db, PlanCreate(title="Learn AI automation", sub_plans=[
        PlanCreate(title="Python basics"), PlanCreate(title="n8n"), PlanCreate(title="Build project"),
        PlanCreate(title="Portfolio")]))
    kids = plans.descendants(db, p.id)
    assert len(kids) == 4
    plans.update_plan(db, kids[0].id, PlanUpdate(status="done"))
    plans.update_plan(db, kids[1].id, PlanUpdate(progress=50))
    db.refresh(p)
    assert p.progress == round((100 + 50) / 4)
    assert p.status == "in_progress"
    for k in kids:
        plans.update_plan(db, k.id, PlanUpdate(status="done"))
    db.refresh(p)
    assert p.status == "done" and p.progress == 100
    assert sorted(plans.delete_plan(db, p.id)) == sorted([p.id] + [k.id for k in kids])


def test_reminder_local_time_and_repeat(db):
    r = reminders.create_reminder(db, ReminderCreate(title="Study Odoo", remind_at=datetime(2026, 11, 26, 20, 0), repeat="daily"))
    local = r.remind_at.astimezone(TZ)
    assert (local.hour, local.minute) == (20, 0)
    now = r.remind_at + timedelta(minutes=1)
    assert [x.id for x in reminders.due_reminders(db, now)] == [r.id]
    reminders.mark_sent(db, r, now)
    r = db.get(Reminder, r.id)
    assert r.status == "pending" and r.remind_at.astimezone(TZ).date() == date(2026, 11, 27)
    assert reminders.due_reminders(db, now) == []


def test_free_slots(db):
    d = date(2026, 11, 26)
    schedule.create_activity(db, ActivityCreate(title="Work", date=d, start_time=time(9), end_time=time(17)))
    schedule.create_activity(db, ActivityCreate(title="Gym", date=d, start_time=time(19), end_time=time(20)))
    slots = schedule.free_slots(db, d)
    assert slots == [
        {"start": "17:00", "end": "19:00", "minutes": 120},
        {"start": "20:00", "end": "23:00", "minutes": 180},
    ]


def test_repeating_activity(db):
    schedule.create_activity(db, ActivityCreate(title="Gym", date=date(2026, 11, 23), repeat="weekly", start_time=time(7)))
    assert schedule.activities_on(db, date(2026, 11, 30))
    assert not schedule.activities_on(db, date(2026, 11, 29))
