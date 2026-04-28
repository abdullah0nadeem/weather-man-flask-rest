"""Authentication resources (login, JWT issuance)."""

from __future__ import annotations

from typing import Any

from flask import current_app, request
from flask_jwt_extended import create_access_token
from flask_restful import Resource
from werkzeug.security import check_password_hash

from services.user_store import UserNotFoundError, UserStore
from validators import ValidationError


class LoginResource(Resource):
    """POST /auth/login → JWT access token."""

    def post(self) -> tuple[dict[str, Any], int]:
        body = request.get_json(silent=True) or {}
        username = body.get("username")
        password = body.get("password")
        if not isinstance(username, str) or not isinstance(password, str):
            raise ValidationError("username and password are required.")

        store: UserStore = current_app.config["USER_STORE"]
        try:
            record = store.get_credentials(username.strip())
        except UserNotFoundError:
            return {"error": "Invalid credentials."}, 401

        if not check_password_hash(record["password_hash"], password):
            return {"error": "Invalid credentials."}, 401

        token = create_access_token(identity=record["username"])
        return {"access_token": token, "token_type": "Bearer"}, 200
