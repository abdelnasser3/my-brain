from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.timeutil import today_local, utcnow
from app.models import Plan
from app.schemas import PlanCreate, PlanOut, PlanUpdate
from app.services.common import NotFound, get_or_404, update_fields


def _sync_status_progress(plan: Plan, changed: dict) -> None:
    if plan.status == "done":
        plan.progress = 100
        plan.completed_at = plan.completed_at or utcnow()
    else:
        plan.completed_at = None
        if "progress" in changed and plan.progress == 100 and "status" not in changed:
            plan.status = "done"
            plan.completed_at = utcnow()
        elif "progress" in changed and 0 < plan.progress < 100 and plan.status == "todo":
            plan.status = "in_progress"


def _children(db: Session, plan_id: int) -> list[Plan]:
    return list(db.scalars(select(Plan).where(Plan.parent_id == plan_id).order_by(Plan.sort_order, Plan.id)))


def recompute_up(db: Session, parent_id: int | None) -> None:
    """Parent progress = average of its non-cancelled children's progress."""
    while parent_id:
        parent = db.get(Plan, parent_id)
        if parent is None:
            return
        kids = [k for k in _children(db, parent.id) if k.status != "cancelled"]
        if kids:
            parent.progress = round(sum(k.progress for k in kids) / len(kids))
            if all(k.status == "done" for k in kids):
                parent.status = "done"
                parent.completed_at = parent.completed_at or utcnow()
            elif parent.status in ("todo", "done") and any(k.progress > 0 for k in kids):
                parent.status = "in_progress"
                parent.completed_at = None
        parent_id = parent.parent_id
    db.flush()


def _create(db: Session, data: PlanCreate, parent_id: int | None, order: int = 0) -> Plan:
    plan = Plan(
        parent_id=parent_id,
        title=data.title,
        description=data.description,
        priority=data.priority,
        status=data.status,
        start_date=data.start_date,
        deadline=data.deadline,
        progress=data.progress,
        sort_order=order,
    )
    _sync_status_progress(plan, {"progress": data.progress} if data.progress else {})
    db.add(plan)
    db.flush()
    for i, sub in enumerate(data.sub_plans):
        _create(db, sub, plan.id, i)
    return plan


def create_plan(db: Session, data: PlanCreate) -> Plan:
    if data.parent_id:
        get_or_404(db, Plan, data.parent_id)
    plan = _create(db, data, data.parent_id)
    recompute_up(db, plan.id if data.sub_plans else None)
    recompute_up(db, plan.parent_id)
    db.commit()
    return plan


def update_plan(db: Session, plan_id: int, data: PlanUpdate) -> Plan:
    plan = get_or_404(db, Plan, plan_id)
    old_parent = plan.parent_id
    if data.parent_id == plan.id:
        raise ValueError("A plan cannot be its own parent")
    changed = update_fields(plan, data)
    _sync_status_progress(plan, changed)
    db.flush()
    recompute_up(db, plan.parent_id)
    if old_parent != plan.parent_id:
        recompute_up(db, old_parent)
    db.commit()
    return plan


def delete_plan(db: Session, plan_id: int) -> list[int]:
    plan = get_or_404(db, Plan, plan_id)
    ids = [plan.id] + [p.id for p in descendants(db, plan.id)]
    parent = plan.parent_id
    db.execute(delete(Plan).where(Plan.id.in_(ids)))
    db.expire_all()
    recompute_up(db, parent)
    db.commit()
    return ids


def descendants(db: Session, plan_id: int) -> list[Plan]:
    out: list[Plan] = []
    for k in _children(db, plan_id):
        out.append(k)
        out.extend(descendants(db, k.id))
    return out


def plan_tree(db: Session, status: str | None = None, root_id: int | None = None) -> list[PlanOut]:
    plans = list(db.scalars(select(Plan).order_by(Plan.sort_order, Plan.id)))
    by_parent: dict[int | None, list[Plan]] = {}
    for p in plans:
        by_parent.setdefault(p.parent_id, []).append(p)

    def build(p: Plan) -> PlanOut:
        out = PlanOut.model_validate(p)
        out.children = [build(c) for c in by_parent.get(p.id, [])]
        return out

    if root_id is not None:
        root = next((p for p in plans if p.id == root_id), None)
        if root is None:
            raise NotFound("Plan", root_id)
        return [build(root)]
    roots = by_parent.get(None, [])
    if status == "active":
        roots = [r for r in roots if r.status in ("todo", "in_progress")]
    elif status:
        roots = [r for r in roots if r.status == status]
    return [build(r) for r in roots]


def overdue_plans(db: Session) -> list[Plan]:
    return list(db.scalars(
        select(Plan).where(Plan.deadline < today_local(), Plan.status.in_(["todo", "in_progress"]))
    ))
