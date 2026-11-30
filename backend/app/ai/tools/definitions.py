"""Every action the assistant can take. Handlers call the same services as the REST API."""
from datetime import date, datetime, time, timedelta
from datetime import date as Date_
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.ai.tools.base import ToolResult, tool
from app.core.timeutil import PERIODS, local_to_utc, now_local, period_range, to_local, today_local
from app.models import Course, MemoryFact, Note, Plan, Reminder, Transaction, WishlistItem
from app.models import Activity
from app.schemas import (
    ActivityCreate, ActivityOut, ActivityUpdate, CourseCreate, CourseOut, CourseUpdate, MemoryFactIn,
    NoteCreate, NoteOut, NoteUpdate, PlanCreate, PlanUpdate, ReminderCreate, ReminderUpdate,
    TransactionCreate, TransactionUpdate, WishlistCreate, WishlistOut, WishlistUpdate,
)
from app.services import finance, plans, reminders, reports, schedule, simple
from app.services.common import get_or_404
from app.services.search import global_search

Period = Literal[
    "today", "yesterday", "this_week", "last_week", "this_month", "last_month", "last_30_days", "this_year", "all_time"
]


# ----------------------------------------------------------------- helpers
def _money(x) -> str:
    v = float(x)
    return f"{v:,.2f}".rstrip("0").rstrip(".")


def tx_view(t: Transaction) -> dict:
    return {"id": t.id, "type": t.type, "amount": float(t.amount), "currency": t.currency,
            "category": t.category.name_en if t.category else None, "description": t.description,
            "date": t.occurred_on.isoformat()}


def rem_view(r: Reminder) -> dict:
    return {"id": r.id, "title": r.title, "notes": r.notes,
            "remind_at_cairo": to_local(r.remind_at).strftime("%Y-%m-%d %H:%M (%A)"),
            "repeat": r.repeat, "status": r.status}


def plan_view(p) -> dict:
    d = {"id": p.id, "title": p.title, "status": p.status, "priority": p.priority, "progress": p.progress,
         "deadline": p.deadline.isoformat() if p.deadline else None}
    kids = getattr(p, "children", None)
    if kids:
        d["sub_plans"] = [plan_view(k) for k in kids]
    return d


def _range(period: str | None, start: date | None, end: date | None, default: str) -> tuple[date, date]:
    if start and end:
        return start, end
    if start:
        return start, start
    return period_range(period or default)


# ----------------------------------------------------------------- finance
class AddTransaction(BaseModel):
    type: Literal["expense", "income", "saving"]
    amount: float = Field(gt=0)
    description: str = Field(description="What it was for, e.g. 'Uber'")
    category: str | None = Field(None, description="Category name from the list in the system prompt; infer it")
    currency: str | None = Field(None, description="ISO code, default EGP")
    date: Date_ | None = Field(None, description="YYYY-MM-DD, default today")


@tool("add_transaction", "Record an expense, income or saving.", AddTransaction, mutates=True)
def add_transaction(db: Session, a: AddTransaction) -> ToolResult:
    t = finance.create_transaction(db, TransactionCreate(
        type=a.type, amount=a.amount, currency=a.currency, category=a.category,
        description=a.description, occurred_on=a.date))
    cat = t.category.name_en if t.category else "Uncategorized"
    label = {"expense": "Expense", "income": "Income", "saving": "Saving"}[t.type]
    return ToolResult(tx_view(t), f"{label} added: {_money(t.amount)} {t.currency} · {cat} · {t.occurred_on}",
                      "transaction", [t.id], True)


class ListTransactions(BaseModel):
    period: Period | None = Field(None, description="Default this_month")
    start: date | None = None
    end: date | None = None
    type: Literal["expense", "income", "saving"] | None = None
    query: str | None = Field(None, description="Text to match in description or category")
    limit: int = 20


@tool("list_transactions", "List transactions with optional filters.", ListTransactions)
def list_transactions(db: Session, a: ListTransactions) -> ToolResult:
    s, e = _range(a.period, a.start, a.end, "this_month")
    rows = finance.list_transactions(db, type=a.type, start=s, end=e, q=a.query, limit=min(a.limit, 50))
    return ToolResult({"start": s.isoformat(), "end": e.isoformat(), "transactions": [tx_view(t) for t in rows]})


class FinanceSummary(BaseModel):
    period: Period | None = Field(None, description="Default this_month")
    start: date | None = None
    end: date | None = None


@tool("finance_summary",
      "Exact totals (income, expenses, savings, net, by category, largest expenses) for a period. "
      "Always use this for 'how much did I spend' questions; never add numbers yourself.", FinanceSummary)
def finance_summary(db: Session, a: FinanceSummary) -> ToolResult:
    s, e = _range(a.period, a.start, a.end, "this_month")
    data = finance.summary(db, s, e)
    data.pop("daily", None)
    return ToolResult(data)


# ----------------------------------------------------------------- reminders
class CreateReminder(BaseModel):
    title: str = Field(description="What to remind about")
    remind_at: datetime | None = Field(None, description="Cairo local time YYYY-MM-DDTHH:MM")
    in_minutes: int | None = Field(None, description="Use instead of remind_at for 'in X minutes/hours'")
    repeat: Literal["none", "daily", "weekly", "monthly"] = "none"
    notes: str = ""


@tool("create_reminder",
      "Create a reminder (push notification at that time). Needs an exact time: if the user gave no time, "
      "ask them instead of calling this.", CreateReminder, mutates=True)
def create_reminder(db: Session, a: CreateReminder) -> ToolResult:
    if a.in_minutes:
        when = (now_local() + timedelta(minutes=a.in_minutes)).replace(tzinfo=None, second=0, microsecond=0)
    elif a.remind_at:
        when = a.remind_at.replace(tzinfo=None) if a.remind_at.tzinfo is None else to_local(a.remind_at).replace(tzinfo=None)
    else:
        raise ValueError("Missing time. Ask the user when to remind them.")
    if local_to_utc(when) < local_to_utc(now_local().replace(tzinfo=None)) - timedelta(minutes=1):
        raise ValueError(f"{when:%Y-%m-%d %H:%M} is in the past. Ask the user for a future time.")
    r = reminders.create_reminder(db, ReminderCreate(title=a.title, remind_at=when, repeat=a.repeat, notes=a.notes))
    rep = "" if a.repeat == "none" else f" · repeats {a.repeat}"
    return ToolResult(rem_view(r), f"Reminder set: {r.title} · {to_local(r.remind_at):%a %d %b %H:%M}{rep}",
                      "reminder", [r.id], True)


class ListReminders(BaseModel):
    status: Literal["upcoming", "sent", "done", "all"] = "upcoming"
    date: Date_ | None = Field(None, description="Only reminders on this Cairo date")


@tool("list_reminders", "List reminders.", ListReminders)
def list_reminders(db: Session, a: ListReminders) -> ToolResult:
    start = end = None
    if a.date:
        start = datetime.combine(a.date, time.min)
        end = datetime.combine(a.date, time.max)
    rows = reminders.list_reminders(db, None if a.status == "all" else a.status, start, end, limit=30)
    return ToolResult([rem_view(r) for r in rows])


# ----------------------------------------------------------------- plans
class SubSubPlan(BaseModel):
    title: str
    deadline: date | None = None
    priority: Literal["low", "medium", "high"] = "medium"


class SubPlan(BaseModel):
    title: str
    description: str = ""
    deadline: date | None = None
    priority: Literal["low", "medium", "high"] = "medium"
    sub_plans: list[SubSubPlan] = Field(default_factory=list)


class CreatePlan(BaseModel):
    title: str
    description: str = ""
    priority: Literal["low", "medium", "high"] = "medium"
    start_date: date | None = None
    deadline: date | None = None
    parent_id: int | None = Field(None, description="Set to add this as a sub-plan of an existing plan")
    sub_plans: list[SubPlan] = Field(default_factory=list,
                                     description="Smaller steps, in order, with realistic deadlines")


def _to_plan_create(p: Any) -> PlanCreate:
    return PlanCreate(
        title=p.title, description=getattr(p, "description", ""), priority=p.priority,
        start_date=getattr(p, "start_date", None), deadline=p.deadline,
        parent_id=getattr(p, "parent_id", None),
        sub_plans=[_to_plan_create(s) for s in getattr(p, "sub_plans", [])],
    )


@tool("create_plan", "Create a plan/goal, optionally broken into sub-plans (2 levels).", CreatePlan, mutates=True)
def create_plan(db: Session, a: CreatePlan) -> ToolResult:
    p = plans.create_plan(db, _to_plan_create(a))
    tree = plans.plan_tree(db, root_id=p.id)[0]
    n = len(plans.descendants(db, p.id))
    extra = f" with {n} sub-plans" if n else ""
    return ToolResult(plan_view(tree), f"Plan created: {p.title}{extra}", "plan", [p.id], True)


class ListPlans(BaseModel):
    status: Literal["active", "done", "cancelled", "all"] = "active"
    plan_id: int | None = Field(None, description="Show one plan with its sub-plans")


@tool("list_plans", "List plans/goals as a tree with progress.", ListPlans)
def list_plans(db: Session, a: ListPlans) -> ToolResult:
    if a.plan_id:
        tree = plans.plan_tree(db, root_id=a.plan_id)
    else:
        tree = plans.plan_tree(db, None if a.status == "all" else a.status)
    return ToolResult([plan_view(p) for p in tree])


# ----------------------------------------------------------------- schedule
class ActivityArg(BaseModel):
    title: str
    date: Date_
    start_time: time | None = Field(None, description="HH:MM")
    end_time: time | None = Field(None, description="HH:MM")
    category: str = Field("general", description="work, study, health, family, personal, errand, ...")
    repeat: Literal["none", "daily", "weekdays", "weekly"] = "none"
    notes: str = ""
    plan_id: int | None = None


class AddActivities(BaseModel):
    activities: list[ActivityArg] = Field(min_length=1)


@tool("add_activities",
      "Add one or more activities to the schedule. When organizing a day, propose the timetable first and only "
      "call this after the user agrees.", AddActivities, mutates=True)
def add_activities(db: Session, a: AddActivities) -> ToolResult:
    created = [schedule.create_activity(db, ActivityCreate(**x.model_dump())) for x in a.activities]
    if len(created) == 1:
        c = created[0]
        t = f" {c.start_time:%H:%M}" if c.start_time else ""
        summary = f"Activity added: {c.title} · {c.date:%a %d %b}{t}"
    else:
        summary = f"{len(created)} activities added to your schedule"
    return ToolResult([ActivityOut.model_validate(c).model_dump(mode="json") for c in created], summary,
                      "activity", [c.id for c in created], True)


class GetSchedule(BaseModel):
    date: Date_ | None = Field(None, description="Default today")
    days: int = Field(1, ge=1, le=14)


@tool("get_schedule",
      "Get activities, free time slots, reminders and plan deadlines for a day (or several days). "
      "Use before organizing a schedule.", GetSchedule)
def get_schedule(db: Session, a: GetSchedule) -> ToolResult:
    start = a.date or today_local()
    out = []
    for i in range(a.days):
        d = start + timedelta(days=i)
        after = now_local().time() if d == today_local() else None
        rems = reminders.list_reminders(db, None, datetime.combine(d, time.min), datetime.combine(d, time.max))
        deadlines = []
        for p in db.query(Plan).filter(Plan.deadline == d, Plan.status.in_(["todo", "in_progress"])):
            deadlines.append({"id": p.id, "title": p.title, "progress": p.progress})
        out.append({
            "date": d.isoformat(), "weekday": d.strftime("%A"),
            "activities": [ActivityOut.model_validate(x).model_dump(mode="json") for x in schedule.activities_on(db, d)],
            "free_slots": schedule.free_slots(db, d, after=after.replace(second=0, microsecond=0) if after else None),
            "reminders": [rem_view(r) for r in rems],
            "plan_deadlines": deadlines,
        })
    active = [plan_view(p) for p in plans.plan_tree(db, "active")][:8]
    return ToolResult({"days": out, "active_plans": active})


# ----------------------------------------------------------------- notes / wishlist / courses
class AddNote(BaseModel):
    content: str
    title: str = Field("", description="Short title; generate one if not given")
    kind: Literal["note", "idea", "thought"] = "note"
    tags: list[str] = Field(default_factory=list)


@tool("add_note", "Save a note, idea or thought.", AddNote, mutates=True)
def add_note(db: Session, a: AddNote) -> ToolResult:
    n = simple.create_note(db, NoteCreate(**a.model_dump()))
    return ToolResult(NoteOut.model_validate(n).model_dump(mode="json"),
                      f"{n.kind.capitalize()} saved: {n.title or n.content[:40]}", "note", [n.id], True)


class SearchNotes(BaseModel):
    query: str | None = None
    kind: Literal["note", "idea", "thought"] | None = None


@tool("search_notes", "Find notes/ideas/thoughts (most recent first if no query).", SearchNotes)
def search_notes(db: Session, a: SearchNotes) -> ToolResult:
    rows = simple.list_notes(db, a.query, a.kind, limit=15)
    return ToolResult([{"id": n.id, "title": n.title, "kind": n.kind, "content": n.content[:500], "tags": n.tags,
                        "created": to_local(n.created_at).strftime("%Y-%m-%d")} for n in rows])


class AddWish(BaseModel):
    name: str
    price: float | None = Field(None, description="Only if the user said it")
    currency: str | None = None
    url: str = ""
    priority: Literal["low", "medium", "high"] = "medium"
    notes: str = ""


@tool("add_wishlist_item", "Add a product/thing to the wishlist.", AddWish, mutates=True)
def add_wishlist_item(db: Session, a: AddWish) -> ToolResult:
    w = simple.create_wish(db, WishlistCreate(**a.model_dump()))
    price = f" · {_money(w.price)} {w.currency}" if w.price is not None else ""
    return ToolResult(WishlistOut.model_validate(w).model_dump(mode="json"),
                      f"Added to wishlist: {w.name}{price}", "wishlist", [w.id], True)


class ListWishlist(BaseModel):
    status: Literal["wanted", "bought", "dropped", "all"] = "wanted"


@tool("list_wishlist", "List wishlist items with total cost.", ListWishlist)
def list_wishlist(db: Session, a: ListWishlist) -> ToolResult:
    rows = simple.list_wishes(db, None if a.status == "all" else a.status)
    totals: dict[str, float] = {}
    for w in rows:
        if w.price is not None:
            totals[w.currency] = round(totals.get(w.currency, 0) + float(w.price), 2)
    return ToolResult({"items": [WishlistOut.model_validate(w).model_dump(mode="json") for w in rows],
                       "total_by_currency": totals})


class AddCourse(BaseModel):
    title: str
    provider: str = Field("", description="Udemy, Coursera, YouTube, ...")
    url: str = ""
    status: Literal["planned", "in_progress", "completed"] = "planned"
    progress: int = Field(0, ge=0, le=100)
    notes: str = ""
    plan_id: int | None = None


@tool("add_course", "Track a course (want to take / studying / completed).", AddCourse, mutates=True)
def add_course(db: Session, a: AddCourse) -> ToolResult:
    c = simple.create_course(db, CourseCreate(**a.model_dump()))
    return ToolResult(CourseOut.model_validate(c).model_dump(mode="json"),
                      f"Course added: {c.title} · {c.status.replace('_', ' ')}", "course", [c.id], True)


class ListCourses(BaseModel):
    status: Literal["planned", "in_progress", "completed", "all"] = "all"


@tool("list_courses", "List courses and progress.", ListCourses)
def list_courses(db: Session, a: ListCourses) -> ToolResult:
    rows = simple.list_courses(db, None if a.status == "all" else a.status)
    return ToolResult([CourseOut.model_validate(c).model_dump(mode="json") for c in rows])


# ----------------------------------------------------------------- generic update / delete
Entity = Literal["transaction", "reminder", "plan", "activity", "note", "wishlist", "course", "memory"]

UPDATERS = {
    "transaction": (TransactionUpdate, finance.update_transaction),
    "reminder": (ReminderUpdate, reminders.update_reminder),
    "plan": (PlanUpdate, plans.update_plan),
    "activity": (ActivityUpdate, schedule.update_activity),
    "note": (NoteUpdate, simple.update_note),
    "wishlist": (WishlistUpdate, simple.update_wish),
    "course": (CourseUpdate, simple.update_course),
}

MODELS = {"transaction": Transaction, "reminder": Reminder, "plan": Plan, "activity": Activity, "note": Note,
          "wishlist": WishlistItem, "course": Course, "memory": MemoryFact}


class UpdateItem(BaseModel):
    entity: Entity
    id: int
    changes: dict[str, Any] = Field(description=(
        "Only the fields to change. transaction: type, amount, currency, category, description, occurred_on. "
        "reminder: title, notes, remind_at (Cairo YYYY-MM-DDTHH:MM), repeat, status(pending|done). "
        "plan: title, description, priority, status(todo|in_progress|done|cancelled), progress(0-100), deadline, "
        "start_date. activity: title, date, start_time, end_time, category, status(planned|done|skipped), repeat. "
        "note: title, content, kind, tags, pinned. wishlist: name, price, currency, url, priority, "
        "status(wanted|bought|dropped), notes. course: title, provider, url, status(planned|in_progress|completed), "
        "progress, notes."))


@tool("update_item",
      "Change an existing item (mark done, reschedule, edit amount, update progress...). Find its id first "
      "with a list/search tool if you don't know it.", UpdateItem, mutates=True)
def update_item(db: Session, a: UpdateItem) -> ToolResult:
    if a.entity == "memory":
        raise ValueError("Memory facts cannot be edited; delete and re-add instead")
    schema, fn = UPDATERS[a.entity]
    changes = dict(a.changes)
    if a.entity == "transaction" and "date" in changes:
        changes["occurred_on"] = changes.pop("date")
    obj = fn(db, a.id, schema.model_validate(changes))
    name = getattr(obj, "title", None) or getattr(obj, "name", None) or getattr(obj, "description", "") or f"#{a.id}"
    fields = ", ".join(f"{k}→{v}" for k, v in changes.items())
    return ToolResult({"id": a.id, "updated": changes}, f"Updated {a.entity} '{name}': {fields}"[:300],
                      a.entity, [a.id], False)


class DeleteItem(BaseModel):
    entity: Entity
    id: int
    confirmed: bool = Field(description="true ONLY after the user explicitly confirmed this deletion")


@tool("delete_item", "Delete an item. Ask the user to confirm first, then call with confirmed=true.",
      DeleteItem, mutates=True)
def delete_item(db: Session, a: DeleteItem) -> ToolResult:
    model = MODELS[a.entity]
    obj = get_or_404(db, model, a.id)
    name = getattr(obj, "title", None) or getattr(obj, "name", None) or getattr(obj, "description", None) \
        or getattr(obj, "content", "")[:40]
    if not a.confirmed:
        return ToolResult({"needs_confirmation": True, "entity": a.entity, "id": a.id, "name": name},
                          "")
    if a.entity == "plan":
        plans.delete_plan(db, a.id)
    else:
        simple.delete_generic(db, model, a.id)
    return ToolResult({"deleted": True}, f"Deleted {a.entity}: {name}", a.entity, [a.id], False)


# ----------------------------------------------------------------- reports / search / memory
class GenerateReport(BaseModel):
    period: Literal["weekly", "monthly"]
    which: Literal["current", "previous"] = Field("current", description="current = this week/month so far")


@tool("generate_report",
      "Build a weekly (Sat-Fri) or monthly report: money + productivity numbers, compared with the previous "
      "period. Use the numbers to give insights and recommendations.", GenerateReport, mutates=True)
def generate_report(db: Session, a: GenerateReport) -> ToolResult:
    rep = reports.generate_report(db, a.period, a.which, with_ai=False)
    stats = dict(rep.stats)
    stats["finance"] = {k: v for k, v in stats["finance"].items() if k != "daily"}
    return ToolResult({"report_id": rep.id, **stats},
                      f"{a.period.capitalize()} report {rep.period_start:%d %b}–{rep.period_end:%d %b} saved",
                      "report", [rep.id], False)


class GlobalSearch(BaseModel):
    query: str


@tool("global_search", "Search everything (notes, plans, courses, wishlist, reminders, transactions).",
      GlobalSearch)
def global_search_tool(db: Session, a: GlobalSearch) -> ToolResult:
    return ToolResult(global_search(db, a.query))


class RememberFact(BaseModel):
    content: str = Field(description="A lasting fact or preference about the user, in one sentence")
    category: Literal["personal", "work", "finance", "health", "preference", "general"] = "general"


@tool("remember_fact",
      "Save a long-term fact/preference about the user (e.g. salary day, goals, habits) for future chats.",
      RememberFact, mutates=True)
def remember_fact(db: Session, a: RememberFact) -> ToolResult:
    f = simple.add_fact(db, MemoryFactIn(content=a.content, category=a.category))
    return ToolResult({"id": f.id}, f"Remembered: {f.content}", "memory", [f.id], True)


# ----------------------------------------------------------------- undo
UNDO_DELETERS = {
    "transaction": finance.delete_transaction,
    "reminder": reminders.delete_reminder,
    "plan": plans.delete_plan,
    "activity": schedule.delete_activity,
    "note": lambda db, i: simple.delete_generic(db, Note, i),
    "wishlist": lambda db, i: simple.delete_generic(db, WishlistItem, i),
    "course": lambda db, i: simple.delete_generic(db, Course, i),
    "memory": lambda db, i: simple.delete_generic(db, MemoryFact, i),
}
