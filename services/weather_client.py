"""OpenWeatherMap HTTP client."""

from __future__ import annotations

from typing import Any

import requests

from config import Config
from models.weather import CurrentWeather, Forecast, ForecastEntry


class WeatherAPIError(Exception):
    """Raised when the upstream weather API returns an error."""

    def __init__(self, message: str, status_code: int = 502) -> None:
        super().__init__(message)
        self.status_code = status_code


class OWMClient:
    """Thin wrapper over OpenWeatherMap REST endpoints."""

    def __init__(self, config: Config) -> None:
        self._config = config
        self._session = requests.Session()

    def __enter__(self) -> "OWMClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self._session.close()

    def current(self, city: str) -> CurrentWeather:
        data = self._get("/weather", {"q": city, "units": "metric"})
        return CurrentWeather.from_owm(data)

    def forecast(self, city: str, kind: str) -> Forecast:
        if kind not in {"hourly", "daily"}:
            raise WeatherAPIError(
                f"Unsupported forecast type: {kind!r}.", status_code=400
            )
        data = self._get("/forecast", {"q": city, "units": "metric"})
        entries = [
            ForecastEntry.from_owm(item) for item in data.get("list", [])
        ]
        if kind == "daily":
            entries = _to_daily(entries)
        return Forecast(
            city=data.get("city", {}).get("name", city),
            kind=kind,
            entries=entries,
        )

    def _get(self, path: str, params: dict[str, Any]) -> dict[str, Any]:
        url = f"{self._config.owm_base_url}{path}"
        params = {**params, "appid": self._config.owm_api_key}
        try:
            response = self._session.get(
                url, params=params, timeout=self._config.owm_timeout
            )
        except requests.RequestException as exc:
            raise WeatherAPIError(
                f"Failed to reach weather provider: {exc}", status_code=502
            ) from exc

        if response.status_code == 404:
            raise WeatherAPIError("City not found.", status_code=404)
        if response.status_code == 401:
            raise WeatherAPIError(
                "Weather provider rejected API key.", status_code=502
            )
        if not response.ok:
            raise WeatherAPIError(
                f"Weather provider error ({response.status_code}).",
                status_code=502,
            )
        try:
            return response.json()
        except ValueError as exc:
            raise WeatherAPIError(
                "Invalid JSON from weather provider.", status_code=502
            ) from exc


def _to_daily(entries: list[ForecastEntry]) -> list[ForecastEntry]:
    """Collapse 3-hour entries into one-per-day (midday sample)."""
    by_day: dict[str, ForecastEntry] = {}
    for entry in entries:
        day = entry.timestamp[:10]
        # Prefer the entry closest to noon UTC for each day.
        existing = by_day.get(day)
        if existing is None or _noon_distance(entry) < _noon_distance(
            existing
        ):
            by_day[day] = entry
    return [by_day[day] for day in sorted(by_day)]


def _noon_distance(entry: ForecastEntry) -> int:
    hour = int(entry.timestamp[11:13]) if len(entry.timestamp) >= 13 else 0
    return abs(hour - 12)
