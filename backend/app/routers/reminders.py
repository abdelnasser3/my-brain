from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import ReminderCreate, ReminderOut, ReminderUpdate
from app.services import reminders as svc

router = APIRouter(prefix="/api/reminders", tags=["reminders"])


@router.get("", response_model=list[ReminderOut])
def list_(status: str | None = None, db: Session = Depends(get_db)):
    return svc.list_reminders(db, status)


@router.post("", response_model=ReminderOut)
def create(data: ReminderCreate, db: Session = Depends(get_db)):
    return svc.create_reminder(db, data)


@router.patch("/{rid}", response_model=ReminderOut)
def update(rid: int, data: ReminderUpdate, db: Session = Depends(get_db)):
    return svc.update_reminder(db, rid, data)


@router.delete("/{rid}")
def delete(rid: int, db: Session = Depends(get_db)):
    svc.delete_reminder(db, rid)
    return {"ok": True}
