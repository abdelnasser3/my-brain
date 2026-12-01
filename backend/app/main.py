import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth import require_auth
from app.config import settings
from app.db import SessionLocal
from app.routers import chat, dashboard, finance, plans, reminders, reports, schedule, simple, system
from app.services.common import NotFound
from app.services.finance import seed_categories

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("mybrain")


def check_production_secrets() -> None:
    """The site is public on the internet: refuse to start in production with weak secrets."""
    if settings.scheduler_mode != "external":
        return
    problems = []
    if len(settings.app_password) < 10 or settings.app_password in ("changeme", "change-me"):
        problems.append("APP_PASSWORD must be at least 10 characters")
    if len(settings.jwt_secret) < 24 or "change-me" in settings.jwt_secret or settings.jwt_secret.startswith("dev-"):
        problems.append("JWT_SECRET must be a long random string")
    if len(settings.cron_secret) < 24 or "change-me" in settings.cron_secret or settings.cron_secret.startswith("dev-"):
        problems.append("CRON_SECRET must be a long random string")
    if problems:
        raise RuntimeError("Refusing to start: " + "; ".join(problems))


def prepare_serverless() -> None:
    """Vercel has no start command, so do what Render's start command did: migrate, check, seed."""
    from alembic import command
    from alembic.config import Config

    here = Path(__file__).resolve().parents[1]
    cfg = Config(str(here / "alembic.ini"))
    cfg.set_main_option("script_location", str(here / "alembic"))
    command.upgrade(cfg, "head")
    check_production_secrets()
    db = SessionLocal()
    try:
        seed_categories(db)
    finally:
        db.close()


if os.environ.get("VERCEL"):
    prepare_serverless()


@asynccontextmanager
async def lifespan(app: FastAPI):
    check_production_secrets()
    db = SessionLocal()
    try:
        seed_categories(db)
    finally:
        db.close()

    scheduler = None
    if settings.scheduler_mode == "local":
        from apscheduler.schedulers.background import BackgroundScheduler

        from app.jobs.tick import run_tick

        scheduler = BackgroundScheduler(timezone=settings.timezone)
        scheduler.add_job(run_tick, "interval", seconds=60, id="tick", max_instances=1, coalesce=True)
        scheduler.start()
        log.info("Local scheduler started (tick every 60 s)")
    yield
    if scheduler:
        scheduler.shutdown(wait=False)


app = FastAPI(title="My Brain API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(NotFound)
async def not_found(_: Request, exc: NotFound):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(ValueError)
async def bad_value(_: Request, exc: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


app.include_router(system.public)
app.include_router(system.private)

protected = [Depends(require_auth)]
for r in (dashboard.router, finance.router, plans.router, schedule.router, reminders.router, simple.router,
          reports.router, chat.router):
    app.include_router(r, dependencies=protected)


# When a built website exists (local "double-click" mode), serve it from the backend too,
# so the whole app runs at http://localhost:8000 without Node.js.
_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (_DIST / "index.html").exists():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=_DIST, html=True), name="web")
