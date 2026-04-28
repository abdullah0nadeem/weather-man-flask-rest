"""Application configuration sourced from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass


class ConfigError(RuntimeError):
    """Raised when required configuration values are missing or invalid."""


@dataclass(frozen=True)
class Config:
    owm_api_key: str
    owm_base_url: str
    owm_timeout: int
    jwt_secret_key: str
    jwt_access_token_expires: int
    cache_ttl_seconds: int
    users_file: str
    lookups_file: str
    admin_username: str | None
    admin_email: str | None
    admin_password: str | None

    @classmethod
    def from_env(cls) -> "Config":
        owm_api_key = os.environ.get("OWM_API_KEY", "").strip()
        if not owm_api_key:
            raise ConfigError("OWM_API_KEY environment variable is required.")

        jwt_secret = os.environ.get("JWT_SECRET_KEY", "").strip()
        if not jwt_secret:
            raise ConfigError(
                "JWT_SECRET_KEY environment variable is required."
            )

        return cls(
            owm_api_key=owm_api_key,
            owm_base_url=os.environ.get(
                "OWM_BASE_URL", "https://api.openweathermap.org/data/2.5"
            ).rstrip("/"),
            owm_timeout=_int_env("OWM_TIMEOUT", 10),
            jwt_secret_key=jwt_secret,
            jwt_access_token_expires=_int_env(
                "JWT_ACCESS_TOKEN_EXPIRES", 3600
            ),
            cache_ttl_seconds=_int_env("CACHE_TTL_SECONDS", 300),
            users_file=os.environ.get("USERS_FILE", "./data/users.json"),
            lookups_file=os.environ.get("LOOKUPS_FILE", "./data/lookups.json"),
            admin_username=_clean(os.environ.get("ADMIN_USERNAME")),
            admin_email=_clean(os.environ.get("ADMIN_EMAIL")),
            admin_password=os.environ.get("ADMIN_PASSWORD") or None,
        )


def _int_env(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer; got {raw!r}.") from exc


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None
