from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import PlanCreate, PlanOut, PlanUpdate
from app.services import plans as svc

router = APIRouter(prefix="/api/plans", tags=["plans"])


@router.get("", response_model=list[PlanOut])
def tree(status: str | None = None, db: Session = Depends(get_db)):
    return svc.plan_tree(db, status)


@router.post("", response_model=list[PlanOut])
def create(data: PlanCreate, db: Session = Depends(get_db)):
    plan = svc.create_plan(db, data)
    return svc.plan_tree(db, root_id=plan.id)


@router.patch("/{plan_id}", response_model=PlanOut)
def update(plan_id: int, data: PlanUpdate, db: Session = Depends(get_db)):
    return PlanOut.model_validate(svc.update_plan(db, plan_id, data))


@router.delete("/{plan_id}")
def delete(plan_id: int, db: Session = Depends(get_db)):
    return {"ok": True, "deleted": svc.delete_plan(db, plan_id)}
