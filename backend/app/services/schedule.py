from datetime import date, datetime, time, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import Activity, Availability
from app.schemas import ActivityCreate, ActivityUpdate, AvailabilityIn
from app.services.common import get_or_404, get_setting, update_fields

DEFAULT_DAY = (time(9, 0), time(23, 0))


def create_activity(db: Session, data: ActivityCreate) -> Activity:
    if data.start_time and data.end_time and data.end_time <= data.start_time:
        raise ValueError("end_time must be after start_time")
    act = Activity(**data.model_dump())
    db.add(act)
    db.commit()
    return act


def update_activity(db: Session, act_id: int, data: ActivityUpdate) -> Activity:
    act = get_or_404(db, Activity, act_id)
    update_fields(act, data)
    db.commit()
    return act


def delete_activity(db: Session, act_id: int) -> None:
    db.delete(get_or_404(db, Activity, act_id))
    db.commit()


def _occurs_on(a: Activity, d: date) -> bool:
    if a.date == d:
        return True
    if a.date > d or a.repeat == "none":
        return False
    if a.repeat == "daily":
        return True
    if a.repeat == "weekdays":  # Egyptian work week: Sunday-Thursday
        return d.weekday() in (6, 0, 1, 2, 3)
    if a.repeat == "weekly":
        return a.date.weekday() == d.weekday()
    return False


def activities_on(db: Session, d: date) -> list[Activity]:
    acts = db.scalars(
        select(Activity).where(or_(Activity.date == d, (Activity.repeat != "none") & (Activity.date <= d)))
    )
    out = [a for a in acts if _occurs_on(a, d)]
    out.sort(key=lambda a: (a.start_time or time(23, 59), a.id))
    return out


def activities_between(db: Session, start: date, end: date) -> dict[str, list[Activity]]:
    days: dict[str, list[Activity]] = {}
    d = start
    while d <= end:
        days[d.isoformat()] = activities_on(db, d)
        d += timedelta(days=1)
    return days


def list_availability(db: Session) -> list[Availability]:
    return list(db.scalars(select(Availability).order_by(Availability.weekday, Availability.start_time)))


def set_availability(db: Session, items: list[AvailabilityIn]) -> list[Availability]:
    for row in list_availability(db):
        db.delete(row)
    for it in items:
        db.add(Availability(**it.model_dump()))
    db.commit()
    return list_availability(db)


def _windows(db: Session, d: date) -> list[tuple[time, time]]:
    rows = [r for r in list_availability(db) if r.weekday == d.weekday()]
    if rows:
        return [(r.start_time, r.end_time) for r in rows]
    day = get_setting(db, "default_day", None)
    if day:
        return [(time.fromisoformat(day["start"]), time.fromisoformat(day["end"]))]
    return [DEFAULT_DAY]


def free_slots(db: Session, d: date, min_minutes: int = 15, after: time | None = None) -> list[dict]:
    busy = sorted(
        (a.start_time, a.end_time or (datetime.combine(d, a.start_time) + timedelta(minutes=30)).time())
        for a in activities_on(db, d)
        if a.start_time and a.status != "skipped"
    )
    slots = []
    for w_start, w_end in _windows(db, d):
        cursor = max(w_start, after) if after else w_start
        for b_start, b_end in busy:
            if b_end <= cursor or b_start >= w_end:
                continue
            if b_start > cursor:
                slots.append((cursor, min(b_start, w_end)))
            cursor = max(cursor, b_end)
        if cursor < w_end:
            slots.append((cursor, w_end))
    out = []
    for s, e in slots:
        minutes = int((datetime.combine(d, e) - datetime.combine(d, s)).total_seconds() // 60)
        if minutes >= min_minutes:
            out.append({"start": s.strftime("%H:%M"), "end": e.strftime("%H:%M"), "minutes": minutes})
    return out
