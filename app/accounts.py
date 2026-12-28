"""Usernames, email addresses and delivery phone numbers.

An account identifier is a username or an email address. It is stored in
lower-case. There is no verification step: a new identifier creates the account
at once, and an existing identifier must match its password.
"""

from __future__ import annotations

import re

#: Lower-case letters, digits and . _ @ + - ; starts with a letter or digit.
USERNAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._@+-]{1,253}$")

INVALID_USERNAME = "Enter a username or email (letters, numbers, . _ @ + -)."


def normalize_phone(value: str) -> str:
    """Return a compact phone number, or an empty string when it is not valid."""
    cleaned = re.sub(r"[\s\-().]", "", (value or "").strip())
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if not re.fullmatch(r"\+?\d{8,15}", cleaned):
        return ""
    return cleaned


def clean_username(value: str) -> str:
    """Canonical username or email, or "" when it is not a valid identifier.

    A phone-style identifier is normalized like a phone number, so an account
    whose username is a phone number still matches when it is typed with spaces.
    Email addresses and usernames are stored in lower-case.
    """
    raw = (value or "").strip()
    if not raw:
        return ""
    if not any(ch.isalpha() for ch in raw):
        return normalize_phone(raw)
    candidate = raw.lower()
    if not USERNAME_PATTERN.fullmatch(candidate):
        return ""
    return candidate
