"""
Shared test setup.

The tests use a temporary database file and a fixed test API key, so
running them never touches your real phishing_protector.db or .env.
"""

import os
import tempfile
from pathlib import Path

# These must be set BEFORE the app is imported.
TEST_DB = Path(tempfile.mkdtemp()) / "test.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB.as_posix()}"
os.environ["ADMIN_API_KEY"] = "test-admin-key"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.core.security import admin_rate_limit, check_rate_limit  # noqa: E402
from app.database.connection import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.ml.prediction_cache import prediction_cache  # noqa: E402

API_KEY = "test-admin-key"
AUTH = {"X-API-Key": API_KEY}


@pytest.fixture
def client():
    """A test client with an empty database for every test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    check_rate_limit.reset()
    admin_rate_limit.reset()
    prediction_cache.clear()

    with TestClient(app) as test_client:
        yield test_client


def check(client, url, client_name="api"):
    """Helper: call POST /api/check and return the JSON response."""
    response = client.post("/api/check", json={"url": url, "client": client_name})
    assert response.status_code == 200, response.text
    return response.json()
