from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.timeutil import now_local, period_range, today_local
from app.db import get_db
from app.models import Course, Note, Plan, WishlistItem
from app.schemas import ActivityOut, CourseOut, ReminderOut
from app.services import finance, reminders, schedule
from app.services.common import default_currency

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def dashboard(db: Session = Depends(get_db)):
    today = today_local()
    start, end = period_range("this_month")
    fin = finance.summary(db, start, end)
    last_start, last_end = period_range("last_month")
    last = finance.summary(db, last_start, last_end)

    upcoming = reminders.list_reminders(db, "upcoming", limit=6)
    plans = list(db.scalars(
        select(Plan).where(Plan.parent_id.is_(None), Plan.status.in_(["todo", "in_progress"]))
        .order_by(Plan.deadline.is_(None), Plan.deadline).limit(6)
    ))
    courses = list(db.scalars(select(Course).where(Course.status == "in_progress").limit(5)))
    wish_total = db.execute(
        select(WishlistItem.currency, func.sum(WishlistItem.price), func.count())
        .where(WishlistItem.status == "wanted").group_by(WishlistItem.currency)
    ).all()

    return {
        "now": now_local().isoformat(timespec="minutes"),
        "currency": default_currency(db),
        "finance": {
            "month": fin["total_in_main_currency"],
            "last_month": last["total_in_main_currency"],
            "by_category": fin["expenses_by_category"][:8],
            "daily": fin["daily"],
            "today_expense": sum(d["expense"] for d in fin["daily"] if d["date"] == today.isoformat()),
        },
        "today": [ActivityOut.model_validate(a).model_dump(mode="json") for a in schedule.activities_on(db, today)],
        "free_slots": schedule.free_slots(db, today, after=now_local().time().replace(second=0, microsecond=0)),
        "reminders": [ReminderOut.model_validate(r).model_dump(mode="json") for r in upcoming],
        "plans": [{"id": p.id, "title": p.title, "progress": p.progress, "status": p.status, "priority": p.priority,
                   "deadline": p.deadline.isoformat() if p.deadline else None,
                   "overdue": bool(p.deadline and p.deadline < today)} for p in plans],
        "courses": [CourseOut.model_validate(c).model_dump(mode="json") for c in courses],
        "counts": {
            "notes": db.scalar(select(func.count()).select_from(Note)) or 0,
            "notes_this_week": db.scalar(select(func.count()).select_from(Note).where(
                Note.created_at >= now_local() - timedelta(days=7))) or 0,
            "wishlist": sum(n for _, _, n in wish_total),
        },
        "wishlist_total": [{"currency": c, "total": float(t or 0)} for c, t, _ in wish_total],
    }
