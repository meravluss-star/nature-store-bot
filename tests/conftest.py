"""Fake model, throwaway SQLite, invented password. Set before the app is imported."""
import os
import tempfile
from pathlib import Path

os.environ.update({
    "APP_ENV": "local",
    "MODEL_PROVIDER": "fake",
    "DATABASE_URL": f"sqlite:///{Path(tempfile.mkdtemp()) / 'test.db'}",
    "CUSTOMER_USERNAME": "test-user",
    "CUSTOMER_PASSWORD": "test-password",
    "SESSION_SECRET": "test-secret",
    "ANTHROPIC_API_KEY": "",
})

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import delete  # noqa: E402

from app.db import Hit, Message, SecurityEvent, SessionLocal, Usage  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def clean():
    yield
    with SessionLocal() as db:
        for table in (Hit, Message, Usage, SecurityEvent):
            db.execute(delete(table))
        db.commit()


@pytest.fixture
def db():
    with SessionLocal() as session:
        yield session


@pytest.fixture
def signed_in(client):
    assert client.post("/api/login", json={"username": "test-user", "password": "test-password"}).status_code == 200
    return client
