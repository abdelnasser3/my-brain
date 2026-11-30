from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.timeutil import add_months, local_to_utc, to_local, utcnow
from app.models import Reminder
from app.schemas import ReminderCreate, ReminderUpdate
from app.services.common import get_or_404, update_fields


def create_reminder(db: Session, data: ReminderCreate) -> Reminder:
    r = Reminder(title=data.title, notes=data.notes, remind_at=local_to_utc(data.remind_at), repeat=data.repeat)
    db.add(r)
    db.commit()
    return r


def update_reminder(db: Session, rid: int, data: ReminderUpdate) -> Reminder:
    r = get_or_404(db, Reminder, rid)
    update_fields(r, data, skip={"remind_at"})
    if data.remind_at:
        r.remind_at = local_to_utc(data.remind_at)
        if data.status is None:
            r.status = "pending"
            r.sent_at = None
    db.commit()
    return r


def delete_reminder(db: Session, rid: int) -> None:
    db.delete(get_or_404(db, Reminder, rid))
    db.commit()


def list_reminders(db: Session, status: str | None = None, start: datetime | None = None,
                   end: datetime | None = None, limit: int = 200) -> list[Reminder]:
    stmt = select(Reminder)
    if status == "upcoming":
        stmt = stmt.where(Reminder.status == "pending")
    elif status:
        stmt = stmt.where(Reminder.status == status)
    if start:
        stmt = stmt.where(Reminder.remind_at >= local_to_utc(start))
    if end:
        stmt = stmt.where(Reminder.remind_at <= local_to_utc(end))
    return list(db.scalars(stmt.order_by(Reminder.remind_at).limit(limit)))


def next_occurrence(r: Reminder, now: datetime) -> datetime | None:
    if r.repeat == "none":
        return None
    local = to_local(r.remind_at)
    while True:
        if r.repeat == "daily":
            local = local + timedelta(days=1)
        elif r.repeat == "weekly":
            local = local + timedelta(weeks=1)
        elif r.repeat == "monthly":
            nd = add_months(local.date(), 1)
            local = local.replace(year=nd.year, month=nd.month, day=nd.day)
        else:
            return None
        utc = local_to_utc(local.replace(tzinfo=None))
        if utc > now:
            return utc


def due_reminders(db: Session, now: datetime | None = None) -> list[Reminder]:
    now = now or utcnow()
    return list(db.scalars(
        select(Reminder).where(Reminder.status == "pending", Reminder.remind_at <= now).order_by(Reminder.remind_at)
    ))


def mark_sent(db: Session, r: Reminder, now: datetime | None = None) -> None:
    now = now or utcnow()
    r.sent_at = now
    nxt = next_occurrence(r, now)
    if nxt:
        r.remind_at = nxt
        r.status = "pending"
    else:
        r.status = "sent"
    db.commit()
