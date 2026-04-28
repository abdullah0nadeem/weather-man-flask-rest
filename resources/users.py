"""User CRUD resources."""

from __future__ import annotations

from typing import Any

from flask import current_app, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_restful import Resource
from werkzeug.security import generate_password_hash

from services.user_store import UserStore
from validators import (
    ForbiddenError,
    ValidationError,
    validate_email,
    validate_password,
    validate_username,
)


def _store() -> UserStore:
    return current_app.config["USER_STORE"]


def _require_self(username: str) -> None:
    identity = get_jwt_identity()
    if not isinstance(identity, str) or identity.lower() != username.lower():
        raise ForbiddenError("Not the resource owner.")


class UserListResource(Resource):
    """POST /users (open signup) - create user. GET /users (auth) - list."""

    method_decorators = {"get": [jwt_required()]}

    def get(self) -> dict[str, Any]:
        return {"data": _store().list_users()}

    def post(self) -> tuple[dict[str, Any], int]:
        body = request.get_json(silent=True) or {}
        username = validate_username(body.get("username"))
        email = validate_email(body.get("email"))
        password = validate_password(body.get("password"))
        password_hash = generate_password_hash(password)
        record = _store().create_user(username, email, password_hash)
        return {"data": record}, 201


class UserResource(Resource):
    """GET / PUT / DELETE on /users/<username>."""

    method_decorators = [jwt_required()]

    def get(self, username: str) -> dict[str, Any]:
        return {"data": _store().get_user(username)}

    def put(self, username: str) -> dict[str, Any]:
        _require_self(username)
        body = request.get_json(silent=True) or {}
        if not isinstance(body, dict) or not body:
            raise ValidationError(
                "Request body must be a non-empty JSON object."
            )
        email = validate_email(body["email"]) if "email" in body else None
        password_hash = (
            generate_password_hash(validate_password(body["password"]))
            if "password" in body
            else None
        )
        if email is None and password_hash is None:
            raise ValidationError(
                "Provide 'email' and/or 'password' to update."
            )
        record = _store().update_user(
            username, email=email, password_hash=password_hash
        )
        return {"data": record}

    def delete(self, username: str) -> dict[str, Any]:
        _require_self(username)
        _store().delete_user(username)
        return {"deleted": username}


class UserLookupsResource(Resource):
    """GET /users/<username>/lookups - per-user weather lookup history."""

    method_decorators = [jwt_required()]

    def get(self, username: str) -> dict[str, Any]:
        _require_self(username)
        return {"data": _store().list_lookups(username)}
