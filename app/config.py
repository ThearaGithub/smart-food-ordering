"""Deployment environment settings: dev, uat and prod.

One variable, ``FOOD_ENV``, selects the stage; everything that differs between
stages lives here so the routes never branch on the environment themselves.
"""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
ENVIRONMENTS = ("dev", "uat", "prod")

#: Used only where a missing key is not a security problem. prod has none, so a
#: forgotten SECRET_KEY fails at startup instead of shipping a public key.
FALLBACK_SECRETS = {
    "dev": "dev-secret-change-me",
    "uat": "uat-secret-change-me",
    "prod": None,
}


def environment() -> str:
    value = os.environ.get("FOOD_ENV", "dev").strip().lower()
    if value not in ENVIRONMENTS:
        raise RuntimeError(f"FOOD_ENV must be one of {ENVIRONMENTS}, got {value!r}")
    return value


def db_path() -> Path:
    """One database file per stage, unless FOOD_DB names a file directly."""
    override = os.environ.get("FOOD_DB")
    if override:
        return Path(override)
    return DATA_DIR / f"food-{environment()}.db"


def database_url() -> str:
    """PostgreSQL URL (Supabase). Empty means use the local SQLite file."""
    return os.environ.get("DATABASE_URL", "").strip()


def secret_key() -> str:
    key = os.environ.get("SECRET_KEY", "").strip()
    if key:
        return key
    fallback = FALLBACK_SECRETS[environment()]
    if fallback is None:
        raise RuntimeError("SECRET_KEY must be set when FOOD_ENV=prod")
    return fallback


def https_only() -> bool:
    """Mark the session cookie Secure; on by default in prod, overridable."""
    default = "1" if environment() == "prod" else "0"
    return os.environ.get("SESSION_HTTPS_ONLY", default).strip() == "1"


def debug() -> bool:
    return environment() == "dev"


def admin_username() -> str:
    return os.environ.get("ADMIN_USERNAME", "admin").strip() or "admin"


def admin_password() -> str:
    """Demo admin password; set ADMIN_PASSWORD in any real deployment."""
    return os.environ.get("ADMIN_PASSWORD", "admin123")


def owner_username() -> str:
    return os.environ.get("OWNER_USERNAME", "owner").strip() or "owner"


def owner_password() -> str:
    """Demo restaurant owner password; set OWNER_PASSWORD in any real deployment."""
    return os.environ.get("OWNER_PASSWORD", "owner123")


def delivery_username() -> str:
    return os.environ.get("DELIVERY_USERNAME", "delivery").strip() or "delivery"


def delivery_password() -> str:
    """Demo delivery password; set DELIVERY_PASSWORD in any real deployment."""
    return os.environ.get("DELIVERY_PASSWORD", "delivery123")


def sms_api_key() -> str:
    return os.environ.get("SENT_API_KEY", "").strip()


def sms_project_id() -> str:
    return os.environ.get("SENT_PROJECT_ID", "").strip()


def sms_api_url() -> str:
    return os.environ.get(
        "SENT_API_URL", "https://api.sent.dm/v1/messages"
    ).strip()


def sms_enabled() -> bool:
    """Real SMS needs both Sent credentials; otherwise the code is shown on the page."""
    return bool(sms_api_key() and sms_project_id())
