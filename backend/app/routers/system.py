from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import check_password, create_token, require_auth, require_auth_or_cron, require_cron
from app.config import settings
from app.core import ratelimit
from app.db import get_db
from app.jobs.tick import tick
from app.notify import push_channels, send_push
from app.services.backup import export_all, import_all
from app.services.common import get_setting, set_setting

public = APIRouter(prefix="/api", tags=["system"])
private = APIRouter(prefix="/api", tags=["system"], dependencies=[Depends(require_auth)])


class LoginIn(BaseModel):
    password: str


@public.get("/health")
def health():
    return {"status": "ok"}


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")


@public.post("/auth/login")
def login(data: LoginIn, request: Request):
    ip = _client_ip(request)
    wait = ratelimit.blocked(ip)
    if wait:
        raise HTTPException(429, f"Too many wrong attempts. Try again in {wait // 60 + 1} minutes.")
    if not check_password(data.password):
        ratelimit.record_failure(ip)
        raise HTTPException(401, "Wrong password")
    ratelimit.reset(ip)
    return {"token": create_token()}


@public.post("/cron/tick", dependencies=[Depends(require_cron)])
def cron_tick(db: Session = Depends(get_db)):
    return tick(db)


@public.get("/export", dependencies=[Depends(require_auth_or_cron)])
def export(db: Session = Depends(get_db)):
    return export_all(db)


@private.post("/import")
def import_(data: dict[str, Any] = Body(...), db: Session = Depends(get_db)):
    if "tables" not in data:
        raise HTTPException(400, "Not a My Brain export file")
    return {"ok": True, "imported": import_all(db, data)}


SETTING_KEYS = {"default_currency", "exchange_rates", "report_language", "default_day", "display_name"}


@private.get("/settings")
def get_settings(db: Session = Depends(get_db)):
    return {
        "default_currency": get_setting(db, "default_currency", settings.default_currency),
        "exchange_rates": get_setting(db, "exchange_rates", {}),
        "report_language": get_setting(db, "report_language", "en"),
        "default_day": get_setting(db, "default_day", {"start": "09:00", "end": "23:00"}),
        "display_name": get_setting(db, "display_name", ""),
        "timezone": settings.timezone,
        "push_channels": push_channels(),
        "ntfy_topic": settings.ntfy_topic,
        "ntfy_server": settings.ntfy_server.rstrip("/"),
        "ai_configured": bool(settings.groq_api_key),
        "ai_model": settings.groq_model,
    }


@private.patch("/settings")
def patch_settings(data: dict[str, Any] = Body(...), db: Session = Depends(get_db)):
    for k, v in data.items():
        if k in SETTING_KEYS:
            set_setting(db, k, v)
    return get_settings(db)


@private.post("/notify/test")
def test_push():
    ok = send_push("If you see this, reminders will reach your phone. ✅", title="My Brain test", tags=["white_check_mark"])
    return {"ok": ok, "configured": bool(push_channels())}
