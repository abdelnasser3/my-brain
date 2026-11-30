from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Report
from app.schemas import ReportOut
from app.services import reports as svc
from app.services.common import get_setting

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("", response_model=list[ReportOut])
def list_(period: str | None = None, db: Session = Depends(get_db)):
    return svc.list_reports(db, period)


@router.post("/generate", response_model=ReportOut)
def generate(period: Literal["weekly", "monthly"] = "weekly",
             which: Literal["current", "previous"] = "current",
             language: Literal["en", "ar"] | None = None, db: Session = Depends(get_db)):
    lang = language or get_setting(db, "report_language", "en")
    return svc.generate_report(db, period, which, lang)


@router.get("/{rid}", response_model=ReportOut)
def get(rid: int, db: Session = Depends(get_db)):
    rep = db.get(Report, rid)
    if not rep:
        raise HTTPException(404, "Report not found")
    return rep
