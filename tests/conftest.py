import os
import tempfile
from pathlib import Path

import pytest

TEST_DIR = Path(tempfile.mkdtemp(prefix="smart-food-tests-"))
os.environ["FOOD_DB"] = str(TEST_DIR / "test.db")
os.environ["SECRET_KEY"] = "test-secret"
# Tests always use the temporary SQLite file, never the configured PostgreSQL.
os.environ.pop("DATABASE_URL", None)

from fastapi.testclient import TestClient  # noqa: E402

from app import config, db  # noqa: E402
from app.main import app  # noqa: E402


def arm_csrf(test_client):
    """Give the client its session CSRF token, sent as a header on every POST.

    The error page renders through page(), so the session issues its token there.
    """
    page = test_client.get("/__csrf__")
    token = page.headers.get("X-CSRF-Token")
    assert token, "the session did not issue a CSRF token"
    test_client.headers["X-CSRF-Token"] = token
    return token


def api_login(test_client, username, password):
    res = test_client.post(
        "/api/login", json={"username": username, "password": password}
    )
    assert res.status_code == 200, res.text


@pytest.fixture()
def client():
    """A signed-in customer with a freshly seeded database."""
    db.init_db(force=True)
    with db.session() as conn:
        db.create_user(conn, "012345678", "secret123")
    with TestClient(app) as test_client:
        arm_csrf(test_client)
        api_login(test_client, "012345678", "secret123")
        yield test_client


@pytest.fixture()
def admin_client():
    """A client signed in with the seeded admin account."""
    db.init_db(force=True)
    with TestClient(app) as test_client:
        arm_csrf(test_client)
        api_login(test_client, config.admin_username(), config.admin_password())
        yield test_client


@pytest.fixture()
def guest():
    """A client with no session, for testing the login gate."""
    db.init_db(force=True)
    with TestClient(app) as test_client:
        arm_csrf(test_client)
        yield test_client


@pytest.fixture()
def conn():
    db.init_db(force=True)
    with db.session() as connection:
        yield connection


def item_id(conn, name: str) -> int:
    row = conn.execute("SELECT id FROM items WHERE name = ?", (name,)).fetchone()
    assert row is not None, f"{name} is not in the seed data"
    return int(row["id"])


@pytest.fixture()
def ids(conn):
    return lambda name: item_id(conn, name)
