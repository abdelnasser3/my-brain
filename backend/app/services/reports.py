import json
import logging
from datetime import date, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.timeutil import add_months, local_to_utc, month_end, month_start, today_local, week_start
from app.models import Activity, Course, Note, Plan, Reminder, Report
from app.services import finance
from app.services.schedule import activities_between

log = logging.getLogger(__name__)


def report_range(period: str, which: str = "previous", ref: date | None = None) -> tuple[date, date]:
    d = ref or today_local()
    if period == "weekly":
        s = week_start(d)
        if which == "previous":
            s -= timedelta(days=7)
        return s, s + timedelta(days=6)
    if period == "monthly":
        s = month_start(d)
        if which == "previous":
            s = add_months(s, -1)
        return s, month_end(s)
    raise ValueError("period must be weekly or monthly")


def compute_stats(db: Session, start: date, end: date) -> dict[str, Any]:
    span = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=span - 1)

    fin = finance.summary(db, start, end)
    prev = finance.summary(db, prev_start, prev_end)
    cur_exp = fin["total_in_main_currency"]["expense"]
    prev_exp = prev["total_in_main_currency"]["expense"]
    change = round((cur_exp - prev_exp) / prev_exp * 100, 1) if prev_exp else None

    prev_by_cat = {c["category"]: c["total"] for c in prev["expenses_by_category"]}
    cat_changes = [
        {"category": c["category"], "total": c["total"], "previous": prev_by_cat.get(c["category"], 0)}
        for c in fin["expenses_by_category"][:6]
    ]

    start_utc = local_to_utc(date_to_dt(start))
    end_utc = local_to_utc(date_to_dt(end + timedelta(days=1)))

    plans_done = list(db.scalars(select(Plan).where(Plan.completed_at >= start_utc, Plan.completed_at < end_utc)))
    active_roots = list(db.scalars(select(Plan).where(Plan.parent_id.is_(None), Plan.status.in_(["todo", "in_progress"]))))
    overdue = list(db.scalars(select(Plan).where(Plan.deadline < today_local(), Plan.status.in_(["todo", "in_progress"]))))

    acts = activities_between(db, start, end)
    act_total = sum(len(v) for v in acts.values())
    act_done = sum(1 for v in acts.values() for a in v if a.status == "done" and a.date >= start)
    planned_minutes = 0
    for day_acts in acts.values():
        for a in day_acts:
            if a.start_time and a.end_time:
                planned_minutes += (a.end_time.hour * 60 + a.end_time.minute) - (a.start_time.hour * 60 + a.start_time.minute)

    rem_total = db.scalar(select(func.count()).select_from(Reminder).where(Reminder.remind_at >= start_utc, Reminder.remind_at < end_utc)) or 0
    rem_done = db.scalar(select(func.count()).select_from(Reminder).where(
        Reminder.remind_at >= start_utc, Reminder.remind_at < end_utc, Reminder.status == "done")) or 0

    courses = list(db.scalars(select(Course).where(Course.status.in_(["in_progress", "completed"]))))
    courses_done = [c for c in courses if c.status == "completed" and c.finish_date and start <= c.finish_date <= end]
    notes_count = db.scalar(select(func.count()).select_from(Note).where(Note.created_at >= start_utc, Note.created_at < end_utc)) or 0

    return {
        "period": {"start": start.isoformat(), "end": end.isoformat(), "days": span},
        "finance": {
            "totals_by_currency": fin["totals_by_currency"],
            "total_in_main_currency": fin["total_in_main_currency"],
            "avg_daily_expense": fin["avg_daily_expense"],
            "expenses_by_category": fin["expenses_by_category"],
            "largest_expenses": fin["largest_expenses"],
            "daily": fin["daily"],
            "previous_period_expense": prev_exp,
            "expense_change_pct": change,
            "category_vs_previous": cat_changes,
        },
        "productivity": {
            "plans_completed": [{"id": p.id, "title": p.title} for p in plans_done],
            "active_plans": [{"id": p.id, "title": p.title, "progress": p.progress,
                              "deadline": p.deadline.isoformat() if p.deadline else None} for p in active_roots],
            "overdue_plans": [{"id": p.id, "title": p.title, "deadline": p.deadline.isoformat()} for p in overdue],
            "activities_scheduled": act_total,
            "activities_done": act_done,
            "planned_hours": round(planned_minutes / 60, 1),
            "reminders_total": rem_total,
            "reminders_done": rem_done,
            "notes_created": notes_count,
            "courses_in_progress": [{"id": c.id, "title": c.title, "progress": c.progress}
                                    for c in courses if c.status == "in_progress"],
            "courses_completed": [{"id": c.id, "title": c.title} for c in courses_done],
        },
    }


def date_to_dt(d: date):
    from datetime import datetime

    return datetime(d.year, d.month, d.day)


def _stats_for_llm(stats: dict) -> dict:
    s = json.loads(json.dumps(stats))
    s["finance"].pop("daily", None)
    return s


def ai_summary(stats: dict, language: str = "en") -> str:
    from app.ai.llm import LLMUnavailable, simple_completion

    lang = "Egyptian Arabic" if language == "ar" else "English"
    prompt = (
        f"You are a personal finance and productivity coach. Write a short report in {lang} "
        "based ONLY on the JSON numbers below. Do not invent or recalculate numbers; quote them as given. "
        "Structure: 1) Headline (one sentence) 2) Money: 2-4 bullets 3) Productivity: 2-3 bullets "
        "4) Recommendations: 3 concrete, actionable bullets tied to the numbers. Use markdown. Max 220 words.\n\n"
        f"```json\n{json.dumps(_stats_for_llm(stats), ensure_ascii=False)}\n```"
    )
    try:
        return simple_completion(prompt)
    except LLMUnavailable as exc:
        log.warning("AI summary skipped: %s", exc)
        return ""


def generate_report(db: Session, period: str, which: str = "previous", language: str = "en",
                    with_ai: bool = True, ref: date | None = None) -> Report:
    start, end = report_range(period, which, ref)
    stats = compute_stats(db, start, end)
    summary = ai_summary(stats, language) if with_ai else ""
    existing = db.scalar(select(Report).where(Report.period == period, Report.period_start == start))
    if existing:
        existing.stats = stats
        existing.ai_summary = summary or existing.ai_summary
        existing.period_end = end
        rep = existing
    else:
        rep = Report(period=period, period_start=start, period_end=end, stats=stats, ai_summary=summary)
        db.add(rep)
    db.commit()
    return rep


def list_reports(db: Session, period: str | None = None) -> list[Report]:
    stmt = select(Report)
    if period:
        stmt = stmt.where(Report.period == period)
    return list(db.scalars(stmt.order_by(Report.period_start.desc())))


def push_text(rep: Report) -> str:
    t = rep.stats["finance"]["total_in_main_currency"]
    p = rep.stats["productivity"]
    cur = t["currency"]
    lines = [
        f"Spent {t['expense']:,.0f} {cur} · Income {t['income']:,.0f} {cur} · Net {t['net']:,.0f} {cur}",
        f"Plans done: {len(p['plans_completed'])} · Activities done: {p['activities_done']}/{p['activities_scheduled']}",
    ]
    ch = rep.stats["finance"].get("expense_change_pct")
    if ch is not None:
        lines.append(f"Spending vs previous period: {ch:+.1f}%")
    return "\n".join(lines)
