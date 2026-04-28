"""Weather and forecast resources."""

from __future__ import annotations

from typing import Any

from flask import current_app, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from flask_restful import Resource

from config import Config
from services.cache import TTLCache
from services.user_store import UserStore, UserStoreError
from services.weather_client import OWMClient
from validators import validate_city, validate_forecast_kind


class _WeatherBase(Resource):
    method_decorators = [jwt_required()]

    @staticmethod
    def _config() -> Config:
        return current_app.config["WEATHER_CONFIG"]

    @staticmethod
    def _store() -> UserStore:
        return current_app.config["USER_STORE"]


class CurrentWeatherResource(_WeatherBase):
    """GET /weather/<city> - current weather (cached)."""

    def get(self, city: str) -> dict[str, Any]:
        normalized = validate_city(city)
        cache: TTLCache[dict[str, Any]] = current_app.config["CURRENT_CACHE"]
        cached = cache.get(normalized.lower())
        if cached is not None:
            payload, from_cache = cached, True
        else:
            with OWMClient(self._config()) as client:
                payload = client.current(normalized).to_dict()
            cache.set(normalized.lower(), payload)
            from_cache = False
        _record_lookup(self._store(), kind="current", city=normalized)
        return {"cached": from_cache, "data": payload}


class ForecastResource(_WeatherBase):
    """GET /forecast/<city>?type=hourly|daily."""

    def get(self, city: str) -> dict[str, Any]:
        normalized = validate_city(city)
        kind = validate_forecast_kind(request.args.get("type"))
        cache: TTLCache[dict[str, Any]] = current_app.config["FORECAST_CACHE"]
        cache_key = f"{normalized.lower()}::{kind}"
        cached = cache.get(cache_key)
        if cached is not None:
            payload, from_cache = cached, True
        else:
            with OWMClient(self._config()) as client:
                payload = client.forecast(normalized, kind).to_dict()
            cache.set(cache_key, payload)
            from_cache = False
        _record_lookup(
            self._store(),
            kind="forecast",
            city=normalized,
            forecast_type=kind,
        )
        return {"cached": from_cache, "data": payload}


def _record_lookup(store: UserStore, **entry: Any) -> None:
    identity = get_jwt_identity()
    if not isinstance(identity, str) or not identity:
        return
    try:
        store.append_lookup(identity, entry)
    except UserStoreError:
        return
