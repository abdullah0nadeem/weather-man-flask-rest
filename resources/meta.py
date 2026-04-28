"""Meta resources: index, health, cache stats/clear."""

from __future__ import annotations

from typing import Any

from flask import current_app
from flask_jwt_extended import jwt_required
from flask_restful import Resource

from services.cache import TTLCache


class IndexResource(Resource):
    """GET / - service descriptor."""

    def get(self) -> dict[str, Any]:
        return {
            "service": "weather_man_flask",
            "auth": "Bearer JWT",
            "routes": [
                "GET /",
                "GET /health",
                "POST /auth/login",
                "POST /users  (open signup)",
                "GET /users  (auth)",
                "GET /users/<username>  (auth)",
                "PUT /users/<username>  (auth, self)",
                "DELETE /users/<username>  (auth, self)",
                "GET /users/<username>/lookups  (auth, self)",
                "GET /weather/<city>  (auth)",
                "GET /forecast/<city>?type=hourly|daily  (auth)",
                "GET /cache/stats  (auth)",
                "DELETE /cache  (auth)",
            ],
        }


class HealthResource(Resource):
    """GET /health - liveness probe."""

    def get(self) -> dict[str, Any]:
        return {"status": "ok"}


class CacheStatsResource(Resource):
    """GET /cache/stats."""

    method_decorators = [jwt_required()]

    def get(self) -> dict[str, Any]:
        current: TTLCache[Any] = current_app.config["CURRENT_CACHE"]
        forecast: TTLCache[Any] = current_app.config["FORECAST_CACHE"]
        return {"current": current.stats(), "forecast": forecast.stats()}


class CacheClearResource(Resource):
    """DELETE /cache."""

    method_decorators = [jwt_required()]

    def delete(self) -> dict[str, Any]:
        current_app.config["CURRENT_CACHE"].clear()
        current_app.config["FORECAST_CACHE"].clear()
        return {"cleared": True}
