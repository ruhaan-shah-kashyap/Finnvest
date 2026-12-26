import os, tempfile
from datetime import datetime, timezone
_tmp = tempfile.mkdtemp()
os.environ["FINNOVATE_DB"] = f"sqlite:///{_tmp}/test.db"
os.environ["FINNOVATE_ENV"] = "dev"

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import Base, engine, SessionLocal
from app.seed import seed
from app import security, config, models
from app.routers.auth import guardian_throttle
from app.routers.chat import finny_throttle


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    for t in (security.login_throttle, security.register_throttle, guardian_throttle, finny_throttle):
        t.hits.clear()
    config.ALLOW_EMPTY_LESSONS = True
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def birthday_for_age(age):
    today = datetime.now(timezone.utc).date()
    # February 28 remains a valid date when the target year is not a leap year.
    return today.replace(year=today.year-age, day=min(today.day,28)).isoformat()


def register(client, name="ra_test", pw="goodpass123", email=None):
    r = client.post("/auth/register", json={"username": name, "email": email or f"{name}@ex.com",
                                            "password": pw, "confirm_password": pw, "card_design": 1,
                                            "date_of_birth": birthday_for_age(20), "agree_terms": True, "acknowledge_education": True})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def auth(client):
    return register(client)


@pytest.fixture
def db():
    with SessionLocal() as s:
        yield s
