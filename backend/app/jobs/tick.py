"""One idempotent entry point for every scheduled job.

Production: GitHub Actions calls POST /api/cron/tick every ~10 minutes.
Local dev:  APScheduler calls run_tick() every minute.
"""
import logging
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.timeutil import TZ, to_local, utcnow
from app.db import SessionLocal
from app.models import JobRun
from app.notify import push_enabled, send_push
from app.services import reminders as rem_svc
from app.services import reports as rep_svc
from app.services.common import get_setting

log = logging.getLogger(__name__)


def _once(db: Session, key: str) -> bool:
    """True if the job identified by key has not run yet (and records it)."""
    if db.get(JobRun, key):
        return False
    db.add(JobRun(key=key))
    db.commit()
    return True


def send_due_reminders(db: Session, now: datetime) -> list[int]:
    sent = []
    for r in rem_svc.due_reminders(db, now):
        late = now - r.remind_at > timedelta(minutes=30)
        when = to_local(r.remind_at).strftime("%a %d %b, %H:%M")
        msg = r.notes or r.title
        if late:
            msg = f"{msg}\n(late — was due {when})"
        ok = send_push(msg, title=f"⏰ {r.title}", urgent=True, tags=["alarm_clock"])
        if ok or not push_enabled():
            rem_svc.mark_sent(db, r, now)
            sent.append(r.id)
    return sent


def maybe_weekly_report(db: Session, now_local: datetime) -> int | None:
    # Most recent Friday 21:00 that has already passed.
    days_back = (now_local.weekday() - 4) % 7
    friday = now_local.date() - timedelta(days=days_back)
    if days_back == 0 and now_local.hour < 21:
        friday -= timedelta(days=7)
    week_start = friday - timedelta(days=6)
    if (now_local.date() - friday).days > 3:
        return None
    if not _once(db, f"weekly:{week_start.isoformat()}"):
        return None
    lang = get_setting(db, "report_language", "en")
    rep = rep_svc.generate_report(db, "weekly", "current", lang, ref=week_start)
    send_push(rep_svc.push_text(rep), tags=["bar_chart"], title=f"📊 Weekly report {week_start:%d %b}–{friday:%d %b}")
    return rep.id


def maybe_monthly_report(db: Session, now_local: datetime) -> int | None:
    if now_local.day == 1 and now_local.hour < 9:
        return None
    if now_local.day > 4:
        return None
    first_this = now_local.date().replace(day=1)
    prev_month_day = first_this - timedelta(days=1)
    if not _once(db, f"monthly:{prev_month_day:%Y-%m}"):
        return None
    lang = get_setting(db, "report_language", "en")
    rep = rep_svc.generate_report(db, "monthly", "current", lang, ref=prev_month_day)
    send_push(rep_svc.push_text(rep), tags=["bar_chart"], title=f"📊 Monthly report {prev_month_day:%B %Y}")
    return rep.id


def tick(db: Session, now: datetime | None = None) -> dict:
    now = now or utcnow()
    now_local = now.astimezone(TZ)
    result = {"now_cairo": now_local.isoformat(timespec="minutes")}
    result["reminders_sent"] = send_due_reminders(db, now)
    try:
        result["weekly_report"] = maybe_weekly_report(db, now_local)
        result["monthly_report"] = maybe_monthly_report(db, now_local)
    except Exception:  # a report failure must never block reminders
        log.exception("Report generation failed")
        result["report_error"] = True
    return result


def run_tick() -> None:
    db = SessionLocal()
    try:
        res = tick(db)
        if res["reminders_sent"] or res.get("weekly_report") or res.get("monthly_report"):
            log.info("tick: %s", res)
    except Exception:
        log.exception("tick failed")
    finally:
        db.close()
