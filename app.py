"""Flask application factory."""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from flask import Flask, jsonify
from werkzeug.security import generate_password_hash

from config import Config, ConfigError
from extensions import api, jwt
from resources import register_resources
from services.cache import TTLCache
from services.user_store import (
    UserAlreadyExistsError,
    UserStore,
    UserStoreError,
)
from services.weather_client import WeatherAPIError
from validators import (
    ForbiddenError,
    ValidationError,
    validate_email,
    validate_password,
    validate_username,
)

log = logging.getLogger(__name__)


def create_app(config: Config | None = None) -> Flask:
    app = Flask(__name__)

    try:
        weather_config = config or Config.from_env()
    except ConfigError as exc:
        raise RuntimeError(str(exc)) from exc

    app.config["WEATHER_CONFIG"] = weather_config
    app.config["JWT_SECRET_KEY"] = weather_config.jwt_secret_key
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(
        seconds=weather_config.jwt_access_token_expires
    )
    app.config["PROPAGATE_EXCEPTIONS"] = True

    app.config["CURRENT_CACHE"] = TTLCache[dict[str, Any]](
        weather_config.cache_ttl_seconds
    )
    app.config["FORECAST_CACHE"] = TTLCache[dict[str, Any]](
        weather_config.cache_ttl_seconds
    )

    user_store = UserStore(
        weather_config.users_file, weather_config.lookups_file
    )
    app.config["USER_STORE"] = user_store

    _seed_admin(user_store, weather_config)

    jwt.init_app(app)
    register_resources(api)
    api.init_app(app)
    _register_error_handlers(app)
    _register_jwt_handlers()
    return app


def _seed_admin(store: UserStore, config: Config) -> None:
    if not store.is_empty():
        return
    if not (
        config.admin_username
        and config.admin_email
        and config.admin_password
    ):
        log.info(
            "User store empty; ADMIN_USERNAME/EMAIL/PASSWORD not all set, "
            "skipping bootstrap."
        )
        return
    try:
        username = validate_username(config.admin_username)
        email = validate_email(config.admin_email)
        password = validate_password(config.admin_password)
    except ValidationError as exc:
        log.warning("Admin bootstrap skipped: %s", exc)
        return
    try:
        store.create_user(
            username, email, generate_password_hash(password)
        )
        log.info("Bootstrapped admin user %r.", username)
    except UserAlreadyExistsError:
        return


def _register_error_handlers(app: Flask) -> None:
    @app.errorhandler(ValidationError)
    def _on_validation(exc: ValidationError):
        return jsonify({"error": str(exc)}), exc.status_code

    @app.errorhandler(ForbiddenError)
    def _on_forbidden(exc: ForbiddenError):
        return jsonify({"error": str(exc)}), exc.status_code

    @app.errorhandler(UserStoreError)
    def _on_user_store(exc: UserStoreError):
        return jsonify({"error": str(exc)}), exc.status_code

    @app.errorhandler(WeatherAPIError)
    def _on_weather(exc: WeatherAPIError):
        return jsonify({"error": str(exc)}), exc.status_code

    @app.errorhandler(404)
    def _on_404(_):
        return jsonify({"error": "Not found."}), 404

    @app.errorhandler(405)
    def _on_405(_):
        return jsonify({"error": "Method not allowed."}), 405

    @app.errorhandler(500)
    def _on_500(_):
        return jsonify({"error": "Internal server error."}), 500


def _register_jwt_handlers() -> None:
    @jwt.unauthorized_loader
    def _missing(reason: str):
        return jsonify({"error": f"Missing token: {reason}"}), 401

    @jwt.invalid_token_loader
    def _invalid(reason: str):
        return jsonify({"error": f"Invalid token: {reason}"}), 401

    @jwt.expired_token_loader
    def _expired(_jwt_header, _jwt_payload):
        return jsonify({"error": "Token expired."}), 401

    @jwt.revoked_token_loader
    def _revoked(_jwt_header, _jwt_payload):
        return jsonify({"error": "Token revoked."}), 401
