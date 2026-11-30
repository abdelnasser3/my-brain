from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.timeutil import to_local
from app.models import Course, Note, Plan, Reminder, Transaction, WishlistItem


def global_search(db: Session, q: str, limit: int = 8) -> dict[str, list[dict]]:
    def like(col):
        return func.lower(col).like(f"%{q.lower()}%")

    out: dict[str, list[dict]] = {}
    notes = db.scalars(select(Note).where(or_(like(Note.title), like(Note.content))).limit(limit))
    out["notes"] = [{"id": n.id, "title": n.title, "kind": n.kind, "snippet": n.content[:200]} for n in notes]
    plans = db.scalars(select(Plan).where(or_(like(Plan.title), like(Plan.description))).limit(limit))
    out["plans"] = [{"id": p.id, "title": p.title, "status": p.status, "progress": p.progress,
                     "parent_id": p.parent_id} for p in plans]
    courses = db.scalars(select(Course).where(or_(like(Course.title), like(Course.provider))).limit(limit))
    out["courses"] = [{"id": c.id, "title": c.title, "status": c.status, "progress": c.progress} for c in courses]
    wishes = db.scalars(select(WishlistItem).where(like(WishlistItem.name)).limit(limit))
    out["wishlist"] = [{"id": w.id, "name": w.name, "price": float(w.price) if w.price is not None else None,
                        "currency": w.currency, "status": w.status} for w in wishes]
    rems = db.scalars(select(Reminder).where(like(Reminder.title)).order_by(Reminder.remind_at.desc()).limit(limit))
    out["reminders"] = [{"id": r.id, "title": r.title, "remind_at": to_local(r.remind_at).strftime("%Y-%m-%d %H:%M"),
                         "status": r.status} for r in rems]
    txs = db.scalars(select(Transaction).where(like(Transaction.description))
                     .order_by(Transaction.occurred_on.desc()).limit(limit)).unique()
    out["transactions"] = [{"id": t.id, "type": t.type, "amount": float(t.amount), "currency": t.currency,
                            "description": t.description, "date": t.occurred_on.isoformat()} for t in txs]
    return {k: v for k, v in out.items() if v}
