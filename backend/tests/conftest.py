import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_tmp}/test.db"
os.environ["SCHEDULER_MODE"] = "test"  # no scheduler, no production secret check
os.environ["APP_PASSWORD"] = "test-pass"
os.environ["CRON_SECRET"] = "cron-test"
os.environ["GROQ_API_KEY"] = ""
os.environ["PUSHOVER_TOKEN"] = ""
os.environ["PUSHOVER_USER"] = ""
os.environ["NTFY_TOPIC"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.services.finance import seed_categories  # noqa: E402


@pytest.fixture(autouse=True)
def fresh_db():
    from app.core import ratelimit

    ratelimit.clear_all()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    db = SessionLocal()
    seed_categories(db)
    db.close()
    yield


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


@pytest.fixture
def client():
    from app.main import app

    with TestClient(app) as c:
        token = c.post("/api/auth/login", json={"password": "test-pass"}).json()["token"]
        c.headers["Authorization"] = f"Bearer {token}"
        yield c
