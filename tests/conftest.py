import os
import tempfile
from pathlib import Path

import pytest

TEST_DIR = Path(tempfile.mkdtemp(prefix="smart-food-tests-"))
os.environ["FOOD_DB"] = str(TEST_DIR / "test.db")
os.environ["SECRET_KEY"] = "test-secret"

from fastapi.testclient import TestClient  # noqa: E402

from app import config, db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    """A signed-in customer with a freshly seeded database."""
    db.init_db(force=True)
    with TestClient(app) as test_client:
        test_client.post(
            "/signup",
            data={"username": "tester", "password": "secret123", "confirm": "secret123"},
        )
        yield test_client


@pytest.fixture()
def admin_client():
    """A client signed in with the seeded admin account."""
    db.init_db(force=True)
    with TestClient(app) as test_client:
        test_client.post(
            "/login",
            data={"username": config.admin_username(), "password": config.admin_password()},
        )
        yield test_client


@pytest.fixture()
def guest():
    """A client with no session, for testing the login gate."""
    db.init_db(force=True)
    with TestClient(app) as test_client:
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
