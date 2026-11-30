"""Pydantic schemas shared by REST routers and AI tools."""
from datetime import date, datetime, time
from datetime import date as Date_
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TxType = Literal["income", "expense", "saving"]
Priority = Literal["low", "medium", "high"]
PlanStatus = Literal["todo", "in_progress", "done", "cancelled"]
ActivityStatus = Literal["planned", "done", "skipped"]
ActivityRepeat = Literal["none", "daily", "weekdays", "weekly"]
ReminderRepeat = Literal["none", "daily", "weekly", "monthly"]
ReminderStatus = Literal["pending", "sent", "done"]
NoteKind = Literal["note", "idea", "thought"]
WishStatus = Literal["wanted", "bought", "dropped"]
CourseStatus = Literal["planned", "in_progress", "completed"]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


def _upper(v: str | None) -> str | None:
    return v.strip().upper() if isinstance(v, str) else v


# ---------- Categories ----------
class CategoryIn(BaseModel):
    name_en: str
    name_ar: str = ""
    kind: TxType = "expense"
    icon: str = "circle"
    color: str = "#64748b"


class CategoryOut(ORM, CategoryIn):
    id: int


# ---------- Transactions ----------
class TransactionCreate(BaseModel):
    type: TxType
    amount: Decimal = Field(gt=0)
    currency: str | None = None
    category_id: int | None = None
    category: str | None = Field(None, description="Category name (alternative to category_id)")
    description: str = ""
    occurred_on: date | None = None

    _cur = field_validator("currency")(lambda cls, v: _upper(v))


class TransactionUpdate(BaseModel):
    type: TxType | None = None
    amount: Decimal | None = Field(None, gt=0)
    currency: str | None = None
    category_id: int | None = None
    category: str | None = None
    description: str | None = None
    occurred_on: date | None = None

    _cur = field_validator("currency")(lambda cls, v: _upper(v))


class TransactionOut(ORM):
    id: int
    type: TxType
    amount: Decimal
    currency: str
    category_id: int | None
    category: CategoryOut | None
    description: str
    occurred_on: date
    created_at: datetime


# ---------- Plans ----------
class PlanCreate(BaseModel):
    title: str = Field(min_length=1)
    description: str = ""
    priority: Priority = "medium"
    status: PlanStatus = "todo"
    start_date: date | None = None
    deadline: date | None = None
    progress: int = Field(0, ge=0, le=100)
    parent_id: int | None = None
    sub_plans: list["PlanCreate"] = Field(default_factory=list)


class PlanUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    priority: Priority | None = None
    status: PlanStatus | None = None
    start_date: date | None = None
    deadline: date | None = None
    progress: int | None = Field(None, ge=0, le=100)
    parent_id: int | None = None


class PlanOut(ORM):
    id: int
    parent_id: int | None
    title: str
    description: str
    priority: Priority
    status: PlanStatus
    start_date: date | None
    deadline: date | None
    progress: int
    completed_at: datetime | None
    created_at: datetime
    children: list["PlanOut"] = Field(default_factory=list)


# ---------- Activities ----------
class ActivityCreate(BaseModel):
    title: str = Field(min_length=1)
    date: Date_
    start_time: time | None = None
    end_time: time | None = None
    category: str = "general"
    status: ActivityStatus = "planned"
    repeat: ActivityRepeat = "none"
    notes: str = ""
    plan_id: int | None = None


class ActivityUpdate(BaseModel):
    title: str | None = None
    date: Date_ | None = None
    start_time: time | None = None
    end_time: time | None = None
    category: str | None = None
    status: ActivityStatus | None = None
    repeat: ActivityRepeat | None = None
    notes: str | None = None
    plan_id: int | None = None


class ActivityOut(ORM):
    id: int
    title: str
    date: Date_
    start_time: time | None
    end_time: time | None
    category: str
    status: ActivityStatus
    repeat: ActivityRepeat
    notes: str
    plan_id: int | None


class AvailabilityIn(BaseModel):
    weekday: int = Field(ge=0, le=6)
    start_time: time
    end_time: time


class AvailabilityOut(ORM, AvailabilityIn):
    id: int


# ---------- Reminders ----------
class ReminderCreate(BaseModel):
    title: str = Field(min_length=1)
    notes: str = ""
    remind_at: datetime = Field(description="Cairo local time if no timezone given")
    repeat: ReminderRepeat = "none"


class ReminderUpdate(BaseModel):
    title: str | None = None
    notes: str | None = None
    remind_at: datetime | None = None
    repeat: ReminderRepeat | None = None
    status: ReminderStatus | None = None


class ReminderOut(ORM):
    id: int
    title: str
    notes: str
    remind_at: datetime
    repeat: ReminderRepeat
    status: ReminderStatus
    sent_at: datetime | None
    created_at: datetime


# ---------- Notes ----------
class NoteCreate(BaseModel):
    title: str = ""
    content: str = ""
    kind: NoteKind = "note"
    tags: list[str] = Field(default_factory=list)
    pinned: bool = False


class NoteUpdate(BaseModel):
    title: str | None = None
    content: str | None = None
    kind: NoteKind | None = None
    tags: list[str] | None = None
    pinned: bool | None = None


class NoteOut(ORM, NoteCreate):
    id: int
    created_at: datetime
    updated_at: datetime


# ---------- Wishlist ----------
class WishlistCreate(BaseModel):
    name: str = Field(min_length=1)
    price: Decimal | None = Field(None, ge=0)
    currency: str | None = None
    url: str = ""
    priority: Priority = "medium"
    status: WishStatus = "wanted"
    notes: str = ""

    _cur = field_validator("currency")(lambda cls, v: _upper(v))


class WishlistUpdate(BaseModel):
    name: str | None = None
    price: Decimal | None = Field(None, ge=0)
    currency: str | None = None
    url: str | None = None
    priority: Priority | None = None
    status: WishStatus | None = None
    notes: str | None = None

    _cur = field_validator("currency")(lambda cls, v: _upper(v))


class WishlistOut(ORM):
    id: int
    name: str
    price: Decimal | None
    currency: str
    url: str
    priority: Priority
    status: WishStatus
    notes: str
    created_at: datetime


# ---------- Courses ----------
class CourseCreate(BaseModel):
    title: str = Field(min_length=1)
    provider: str = ""
    url: str = ""
    status: CourseStatus = "planned"
    progress: int = Field(0, ge=0, le=100)
    start_date: date | None = None
    finish_date: date | None = None
    notes: str = ""
    plan_id: int | None = None


class CourseUpdate(BaseModel):
    title: str | None = None
    provider: str | None = None
    url: str | None = None
    status: CourseStatus | None = None
    progress: int | None = Field(None, ge=0, le=100)
    start_date: date | None = None
    finish_date: date | None = None
    notes: str | None = None
    plan_id: int | None = None


class CourseOut(ORM, CourseCreate):
    id: int
    created_at: datetime


# ---------- Reports ----------
class ReportOut(ORM):
    id: int
    period: Literal["weekly", "monthly"]
    period_start: date
    period_end: date
    stats: dict[str, Any]
    ai_summary: str
    created_at: datetime


# ---------- Memory / chat ----------
class MemoryFactIn(BaseModel):
    content: str = Field(min_length=1)
    category: str = "general"


class MemoryFactOut(ORM, MemoryFactIn):
    id: int
    created_at: datetime


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: int | None = None
    language: Literal["en", "ar"] | None = None


class ActionOut(BaseModel):
    id: int | None = None
    tool: str
    summary: str
    entity_type: str = ""
    entity_ids: list[int] = Field(default_factory=list)
    undoable: bool = False
    undone: bool = False
    ok: bool = True


class ChatResponse(BaseModel):
    conversation_id: int
    reply: str
    actions: list[ActionOut]


class ConversationOut(ORM):
    id: int
    title: str
    created_at: datetime
    updated_at: datetime


class ChatMessageOut(ORM):
    id: int
    role: str
    content: str
    actions: list[dict[str, Any]]
    created_at: datetime


PlanCreate.model_rebuild()
PlanOut.model_rebuild()
