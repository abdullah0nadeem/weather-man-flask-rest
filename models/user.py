"""User domain dataclass."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    username: str
    email: str
    created_at: str
    updated_at: str
