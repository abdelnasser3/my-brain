from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.timeutil import period_range
from app.db import get_db
from app.schemas import CategoryIn, CategoryOut, TransactionCreate, TransactionOut, TransactionUpdate
from app.services import finance as svc

router = APIRouter(prefix="/api/finance", tags=["finance"])


@router.get("/categories", response_model=list[CategoryOut])
def categories(db: Session = Depends(get_db)):
    return svc.list_categories(db)


@router.post("/categories", response_model=CategoryOut)
def add_category(data: CategoryIn, db: Session = Depends(get_db)):
    return svc.create_category(db, data)


@router.get("/transactions", response_model=list[TransactionOut])
def transactions(type: str | None = None, category_id: int | None = None, start: date | None = None,
                 end: date | None = None, q: str | None = None, limit: int = 200, offset: int = 0,
                 db: Session = Depends(get_db)):
    return svc.list_transactions(db, type=type, category_id=category_id, start=start, end=end, q=q,
                                 limit=limit, offset=offset)


@router.post("/transactions", response_model=TransactionOut)
def add_transaction(data: TransactionCreate, db: Session = Depends(get_db)):
    return svc.create_transaction(db, data)


@router.patch("/transactions/{tx_id}", response_model=TransactionOut)
def edit_transaction(tx_id: int, data: TransactionUpdate, db: Session = Depends(get_db)):
    return svc.update_transaction(db, tx_id, data)


@router.delete("/transactions/{tx_id}")
def remove_transaction(tx_id: int, db: Session = Depends(get_db)):
    svc.delete_transaction(db, tx_id)
    return {"ok": True}


@router.get("/summary")
def summary(period: str = "this_month", start: date | None = None, end: date | None = None,
            db: Session = Depends(get_db)):
    if not (start and end):
        start, end = period_range(period)
    return svc.summary(db, start, end)
