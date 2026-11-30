from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.timeutil import today_local
from app.db import get_db
from app.schemas import ActivityCreate, ActivityOut, ActivityUpdate, AvailabilityIn, AvailabilityOut
from app.services import schedule as svc

router = APIRouter(prefix="/api/schedule", tags=["schedule"])


@router.get("/activities")
def activities(start: date | None = None, end: date | None = None, db: Session = Depends(get_db)):
    start = start or today_local()
    end = end or start
    if (end - start).days > 62:
        end = start + timedelta(days=62)
    days = svc.activities_between(db, start, end)
    return {d: [ActivityOut.model_validate(a).model_dump(mode="json") for a in acts] for d, acts in days.items()}


@router.post("/activities", response_model=ActivityOut)
def create(data: ActivityCreate, db: Session = Depends(get_db)):
    return svc.create_activity(db, data)


@router.patch("/activities/{act_id}", response_model=ActivityOut)
def update(act_id: int, data: ActivityUpdate, db: Session = Depends(get_db)):
    return svc.update_activity(db, act_id, data)


@router.delete("/activities/{act_id}")
def delete(act_id: int, db: Session = Depends(get_db)):
    svc.delete_activity(db, act_id)
    return {"ok": True}


@router.get("/free-slots")
def free(day: date | None = None, db: Session = Depends(get_db)):
    return svc.free_slots(db, day or today_local())


@router.get("/availability", response_model=list[AvailabilityOut])
def availability(db: Session = Depends(get_db)):
    return svc.list_availability(db)


@router.put("/availability", response_model=list[AvailabilityOut])
def set_availability(items: list[AvailabilityIn], db: Session = Depends(get_db)):
    return svc.set_availability(db, items)
