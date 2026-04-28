"""Weather domain dataclasses."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass(frozen=True)
class CurrentWeather:
    city: str
    country: str | None
    description: str
    temperature_c: float
    feels_like_c: float
    humidity: int
    wind_speed_ms: float
    observed_at: str

    @classmethod
    def from_owm(cls, data: dict[str, Any]) -> "CurrentWeather":
        weather = (data.get("weather") or [{}])[0]
        main = data.get("main") or {}
        wind = data.get("wind") or {}
        sys = data.get("sys") or {}
        timestamp = _iso_from_unix(data.get("dt"))
        return cls(
            city=str(data.get("name") or ""),
            country=sys.get("country"),
            description=str(weather.get("description") or ""),
            temperature_c=_as_float(main.get("temp")),
            feels_like_c=_as_float(main.get("feels_like")),
            humidity=int(main.get("humidity") or 0),
            wind_speed_ms=_as_float(wind.get("speed")),
            observed_at=timestamp,
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ForecastEntry:
    timestamp: str
    description: str
    temperature_c: float
    feels_like_c: float
    humidity: int
    wind_speed_ms: float

    @classmethod
    def from_owm(cls, item: dict[str, Any]) -> "ForecastEntry":
        weather = (item.get("weather") or [{}])[0]
        main = item.get("main") or {}
        wind = item.get("wind") or {}
        return cls(
            timestamp=_iso_from_unix(item.get("dt")),
            description=str(weather.get("description") or ""),
            temperature_c=_as_float(main.get("temp")),
            feels_like_c=_as_float(main.get("feels_like")),
            humidity=int(main.get("humidity") or 0),
            wind_speed_ms=_as_float(wind.get("speed")),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Forecast:
    city: str
    kind: str
    entries: list[ForecastEntry]

    def to_dict(self) -> dict[str, Any]:
        return {
            "city": self.city,
            "kind": self.kind,
            "entries": [entry.to_dict() for entry in self.entries],
        }


def _iso_from_unix(value: Any) -> str:
    try:
        ts = int(value)
    except (TypeError, ValueError):
        return ""
    return (
        datetime.fromtimestamp(ts, tz=timezone.utc)
        .replace(microsecond=0)
        .isoformat()
    )


def _as_float(value: Any) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0
