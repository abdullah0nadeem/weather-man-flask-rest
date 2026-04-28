"""JSON-backed user + lookup history persistence."""

from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime, timezone
from typing import Any


class UserStoreError(Exception):
    """Base error for user store operations."""

    status_code = 400

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        if status_code is not None:
            self.status_code = status_code


class UserNotFoundError(UserStoreError):
    def __init__(self, username: str) -> None:
        super().__init__(f"User {username!r} not found.", status_code=404)


class UserAlreadyExistsError(UserStoreError):
    def __init__(self, field: str, value: str) -> None:
        super().__init__(
            f"User with {field} {value!r} already exists.", status_code=409
        )


class UserStore:
    """File-backed users + lookups store. Thread-safe via single lock."""

    def __init__(self, users_file: str, lookups_file: str) -> None:
        self._users_file = users_file
        self._lookups_file = lookups_file
        self._lock = threading.RLock()
        self._ensure_parent_dirs()
        self._users: dict[str, dict[str, Any]] = self._load(self._users_file)
        self._lookups: dict[str, list[dict[str, Any]]] = self._load(
            self._lookups_file
        )

    def is_empty(self) -> bool:
        with self._lock:
            return not self._users

    def create_user(
        self, username: str, email: str, password_hash: str
    ) -> dict[str, Any]:
        with self._lock:
            key = username.lower()
            if key in self._users:
                raise UserAlreadyExistsError("username", username)
            for record in self._users.values():
                if record["email"].lower() == email.lower():
                    raise UserAlreadyExistsError("email", email)

            now = _now_iso()
            record = {
                "username": username,
                "email": email,
                "password_hash": password_hash,
                "created_at": now,
                "updated_at": now,
            }
            self._users[key] = record
            self._persist_users()
            return _public(record)

    def list_users(self) -> list[dict[str, Any]]:
        with self._lock:
            return [_public(r) for r in self._users.values()]

    def get_user(self, username: str) -> dict[str, Any]:
        return _public(self._require(username))

    def get_credentials(self, username: str) -> dict[str, Any]:
        with self._lock:
            return dict(self._require(username))

    def update_user(
        self,
        username: str,
        *,
        email: str | None = None,
        password_hash: str | None = None,
    ) -> dict[str, Any]:
        with self._lock:
            record = self._require(username)

            if email is not None:
                key = username.lower()
                for k, other in self._users.items():
                    if k == key:
                        continue
                    if other["email"].lower() == email.lower():
                        raise UserAlreadyExistsError("email", email)
                record = {**record, "email": email}

            if password_hash is not None:
                record = {**record, "password_hash": password_hash}

            record = {**record, "updated_at": _now_iso()}
            self._users[username.lower()] = record
            self._persist_users()
            return _public(record)

    def delete_user(self, username: str) -> None:
        with self._lock:
            key = username.lower()
            if key not in self._users:
                raise UserNotFoundError(username)
            del self._users[key]
            self._lookups.pop(key, None)
            self._persist_users()
            self._persist_lookups()

    def append_lookup(
        self, username: str, entry: dict[str, Any]
    ) -> dict[str, Any]:
        with self._lock:
            key = self._require(username)["username"].lower()
            stored = {**entry, "timestamp": _now_iso()}
            self._lookups.setdefault(key, []).append(stored)
            self._persist_lookups()
            return stored

    def list_lookups(self, username: str) -> list[dict[str, Any]]:
        with self._lock:
            key = self._require(username)["username"].lower()
            return list(self._lookups.get(key, []))

    def _require(self, username: str) -> dict[str, Any]:
        record = self._users.get(username.lower())
        if record is None:
            raise UserNotFoundError(username)
        return record

    def _ensure_parent_dirs(self) -> None:
        for path in (self._users_file, self._lookups_file):
            parent = os.path.dirname(os.path.abspath(path))
            os.makedirs(parent, exist_ok=True)

    @staticmethod
    def _load(path: str) -> Any:
        if not os.path.exists(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise UserStoreError(
                f"Corrupt store file {path!r}: {exc}", status_code=500
            ) from exc
        if not isinstance(data, dict):
            raise UserStoreError(
                f"Store file {path!r} must contain a JSON object.",
                status_code=500,
            )
        return data

    def _persist_users(self) -> None:
        _atomic_write_json(self._users_file, self._users)

    def _persist_lookups(self) -> None:
        _atomic_write_json(self._lookups_file, self._lookups)


def _atomic_write_json(path: str, data: Any) -> None:
    parent = os.path.dirname(os.path.abspath(path)) or "."
    fd, tmp_path = tempfile.mkstemp(prefix=".tmp-", dir=parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def _public(record: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in record.items() if k != "password_hash"}


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
