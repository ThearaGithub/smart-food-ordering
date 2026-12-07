"""Environment settings and the /health probe."""

import sqlite3

import pytest

from app import config, db


def test_default_environment_is_dev(monkeypatch):
    monkeypatch.delenv("FOOD_ENV", raising=False)
    assert config.environment() == "dev"
    assert config.debug() is True


def test_environment_is_case_insensitive(monkeypatch):
    monkeypatch.setenv("FOOD_ENV", " UAT ")
    assert config.environment() == "uat"
    assert config.debug() is False


def test_unknown_environment_is_rejected(monkeypatch):
    monkeypatch.setenv("FOOD_ENV", "staging")
    with pytest.raises(RuntimeError):
        config.environment()


def test_each_environment_gets_its_own_database(monkeypatch):
    monkeypatch.delenv("FOOD_DB", raising=False)
    monkeypatch.setenv("FOOD_ENV", "uat")
    assert config.db_path().name == "food-uat.db"
    monkeypatch.setenv("FOOD_ENV", "prod")
    assert config.db_path().name == "food-prod.db"


def test_food_db_overrides_the_environment_path(monkeypatch, tmp_path):
    monkeypatch.setenv("FOOD_DB", str(tmp_path / "custom.db"))
    assert db.db_path().name == "custom.db"


def test_prod_requires_a_secret_key(monkeypatch):
    monkeypatch.setenv("FOOD_ENV", "prod")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        config.secret_key()


def test_dev_and_uat_have_fallback_secrets(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    monkeypatch.setenv("FOOD_ENV", "uat")
    assert config.secret_key() == "uat-secret-change-me"
    monkeypatch.setenv("SECRET_KEY", "real-key")
    assert config.secret_key() == "real-key"


def test_session_cookie_is_secure_only_in_prod_by_default(monkeypatch):
    monkeypatch.delenv("SESSION_HTTPS_ONLY", raising=False)
    monkeypatch.setenv("FOOD_ENV", "uat")
    assert config.https_only() is False
    monkeypatch.setenv("FOOD_ENV", "prod")
    assert config.https_only() is True
    monkeypatch.setenv("SESSION_HTTPS_ONLY", "0")
    assert config.https_only() is False


def test_categories_can_reuse_an_open_connection(conn):
    db.invalidate_menu_cache()
    categories = db.categories(conn)
    assert "Drinks" in categories
    # A copy, so a caller cannot corrupt the cached list.
    categories.append("Not a category")
    assert "Not a category" not in db.categories(conn)


def test_health_reports_the_environment_and_seeded_menu(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "env": "dev",
        "database": "ok",
        "items": 16,
    }


def test_every_response_reports_its_server_side_time(client):
    response = client.get("/")
    assert float(response.headers["X-Response-Time-ms"]) >= 0


def test_health_returns_503_when_the_database_fails(client, monkeypatch):
    from app import main

    class BrokenSession:
        def __enter__(self):
            raise sqlite3.OperationalError("database is locked")

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(main.db, "session", lambda: BrokenSession())
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
