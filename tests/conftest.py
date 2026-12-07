import os
import tempfile
from pathlib import Path

import pytest

TEST_DIR = Path(tempfile.mkdtemp(prefix="smart-food-tests-"))
os.environ["FOOD_DB"] = str(TEST_DIR / "test.db")
os.environ["SECRET_KEY"] = "test-secret"

from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture()
def client():
    """A test client with a freshly seeded database and its own session cookie."""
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
