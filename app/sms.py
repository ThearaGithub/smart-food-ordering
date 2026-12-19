"""Phone numbers and SMS verification codes.

Sending uses Sent when SENT_API_KEY and SENT_PROJECT_ID are set. Without them
the app stays in demo mode: the code is logged and shown on the login page so
the flow can be tested locally and in UAT.
"""

from __future__ import annotations

import logging
import re
import secrets

import httpx

from . import config

logger = logging.getLogger("smartfood.sms")


def normalize_phone(value: str) -> str:
    """Return a compact phone number, or an empty string when it is not valid."""
    cleaned = re.sub(r"[\s\-().]", "", value.strip())
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if not re.fullmatch(r"\+?\d{8,15}", cleaned):
        return ""
    return cleaned


def generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def send_code(phone: str, code: str) -> bool:
    """Send the code. Return True when a real SMS was sent, False in demo mode."""
    if not config.sms_enabled():
        logger.info("SMS demo mode: code for %s is %s", phone, code)
        return False
    response = httpx.post(
        config.sms_api_url(),
        headers={
            "Authorization": f"Bearer {config.sms_api_key()}",
            "Content-Type": "application/json",
        },
        json={
            "project_id": config.sms_project_id(),
            "to": phone,
            "body": f"Your Smart Food Ordering code is {code}. It expires in 5 minutes.",
        },
        timeout=10,
    )
    response.raise_for_status()
    return True
