"""Input validation helpers."""

from __future__ import annotations

import re
from typing import Any

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MAX_CITY_LENGTH = 80


class ValidationError(Exception):
    """Raised when request input fails validation."""

    status_code = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)


class ForbiddenError(Exception):
    """Raised when an authenticated user lacks permission."""

    status_code = 403

    def __init__(self, message: str = "Forbidden.") -> None:
        super().__init__(message)


def validate_username(value: Any) -> str:
    text = _require_str(value, "username")
    if not USERNAME_PATTERN.fullmatch(text):
        raise ValidationError(
            "username must be 3-32 chars: letters, digits, '.', '_', '-'."
        )
    return text


def validate_email(value: Any) -> str:
    text = _require_str(value, "email").lower()
    if len(text) > 254 or not EMAIL_PATTERN.fullmatch(text):
        raise ValidationError("email must be a valid address.")
    return text


def validate_password(value: Any) -> str:
    if not isinstance(value, str):
        raise ValidationError("password must be a string.")
    if not (MIN_PASSWORD_LENGTH <= len(value) <= MAX_PASSWORD_LENGTH):
        raise ValidationError(
            f"password must be {MIN_PASSWORD_LENGTH}-"
            f"{MAX_PASSWORD_LENGTH} chars."
        )
    return value


def validate_city(value: Any) -> str:
    text = _require_str(value, "city")
    if len(text) > MAX_CITY_LENGTH:
        raise ValidationError(
            f"city must be at most {MAX_CITY_LENGTH} chars."
        )
    return text


def validate_forecast_kind(value: Any) -> str:
    text = (value or "hourly")
    if not isinstance(text, str):
        raise ValidationError("forecast type must be a string.")
    kind = text.strip().lower()
    if kind not in {"hourly", "daily"}:
        raise ValidationError("forecast type must be 'hourly' or 'daily'.")
    return kind


def _require_str(value: Any, field: str) -> str:
    if not isinstance(value, str):
        raise ValidationError(f"{field} must be a string.")
    text = value.strip()
    if not text:
        raise ValidationError(f"{field} must not be empty.")
    return text
