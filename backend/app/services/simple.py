"""Notes, wishlist, courses and memory facts: straightforward CRUD."""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Course, MemoryFact, Note, WishlistItem
from app.schemas import (
    CourseCreate, CourseUpdate, MemoryFactIn, NoteCreate, NoteUpdate, WishlistCreate, WishlistUpdate,
)
from app.services.common import default_currency, get_or_404, update_fields


def _like(col, q: str):
    return func.lower(col).like(f"%{q.lower()}%")


# ---------- Notes ----------
def create_note(db: Session, data: NoteCreate) -> Note:
    if not data.title and not data.content:
        raise ValueError("A note needs a title or content")
    n = Note(**data.model_dump())
    db.add(n)
    db.commit()
    return n


def update_note(db: Session, nid: int, data: NoteUpdate) -> Note:
    n = get_or_404(db, Note, nid)
    update_fields(n, data)
    db.commit()
    return n


def list_notes(db: Session, q: str | None = None, kind: str | None = None, limit: int = 200) -> list[Note]:
    stmt = select(Note)
    if kind:
        stmt = stmt.where(Note.kind == kind)
    if q:
        stmt = stmt.where(or_(_like(Note.title, q), _like(Note.content, q)))
    return list(db.scalars(stmt.order_by(Note.pinned.desc(), Note.updated_at.desc()).limit(limit)))


# ---------- Wishlist ----------
def create_wish(db: Session, data: WishlistCreate) -> WishlistItem:
    w = WishlistItem(**data.model_dump(exclude={"currency"}), currency=data.currency or default_currency(db))
    db.add(w)
    db.commit()
    return w


def update_wish(db: Session, wid: int, data: WishlistUpdate) -> WishlistItem:
    w = get_or_404(db, WishlistItem, wid)
    update_fields(w, data)
    db.commit()
    return w


def list_wishes(db: Session, status: str | None = None, q: str | None = None) -> list[WishlistItem]:
    stmt = select(WishlistItem)
    if status:
        stmt = stmt.where(WishlistItem.status == status)
    if q:
        stmt = stmt.where(or_(_like(WishlistItem.name, q), _like(WishlistItem.notes, q)))
    order = {"high": 0, "medium": 1, "low": 2}
    items = list(db.scalars(stmt.order_by(WishlistItem.created_at.desc())))
    items.sort(key=lambda w: (w.status != "wanted", order.get(w.priority, 1)))
    return items


# ---------- Courses ----------
def _sync_course(c: Course, changed: dict) -> None:
    from app.core.timeutil import today_local

    if c.status == "completed":
        c.progress = 100
        c.finish_date = c.finish_date or today_local()
    elif "progress" in changed and c.progress == 100 and "status" not in changed:
        c.status = "completed"
        c.finish_date = c.finish_date or today_local()
    elif c.progress > 0 and c.status == "planned":
        c.status = "in_progress"
    if c.status == "in_progress" and not c.start_date:
        c.start_date = today_local()


def create_course(db: Session, data: CourseCreate) -> Course:
    c = Course(**data.model_dump())
    _sync_course(c, {"progress": c.progress})
    db.add(c)
    db.commit()
    return c


def update_course(db: Session, cid: int, data: CourseUpdate) -> Course:
    c = get_or_404(db, Course, cid)
    changed = update_fields(c, data)
    _sync_course(c, changed)
    db.commit()
    return c


def list_courses(db: Session, status: str | None = None, q: str | None = None) -> list[Course]:
    stmt = select(Course)
    if status:
        stmt = stmt.where(Course.status == status)
    if q:
        stmt = stmt.where(or_(_like(Course.title, q), _like(Course.provider, q)))
    return list(db.scalars(stmt.order_by(Course.updated_at.desc())))


# ---------- Memory ----------
def add_fact(db: Session, data: MemoryFactIn) -> MemoryFact:
    f = MemoryFact(**data.model_dump())
    db.add(f)
    db.commit()
    return f


def list_facts(db: Session) -> list[MemoryFact]:
    return list(db.scalars(select(MemoryFact).order_by(MemoryFact.id)))


def delete_generic(db: Session, model, id_: int) -> None:
    db.delete(get_or_404(db, model, id_))
    db.commit()
