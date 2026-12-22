import os
import pathlib
import sys
import tempfile

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

_TMP = pathlib.Path(tempfile.mkdtemp(prefix="flowfair-test-"))
os.environ.setdefault("DATABASE_URL", f"sqlite:///{_TMP / 'test.db'}")
os.environ["DEVICE_LOOP"] = "0"
os.environ["JWT_SECRET"] = "test-secret"
os.environ["SEED_ON_START"] = "1"

from fastapi.testclient import TestClient  # noqa: E402

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed(db)
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def db():
    with SessionLocal() as session:
        yield session


def login(client, user_id: int = 1) -> dict:
    res = client.post("/api/auth/demo", json={"user_id": user_id})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['token']}"}


def tick(client):
    """Run one device tick by hand, as the background loop would."""
    return app.state.simulator.tick()


def rewind(session_id: int, seconds: float) -> None:
    """Pretend the session started and last ticked `seconds` ago."""
    import datetime as dt

    from app.models import Session as RunSession

    with SessionLocal() as db:
        row = db.get(RunSession, session_id)
        delta = dt.timedelta(seconds=seconds)
        row.started_at = row.started_at - delta
        row.last_tick_at = row.last_tick_at - delta
        db.commit()
