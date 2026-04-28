"""Flask-RESTful resource registration."""

from __future__ import annotations

from flask_restful import Api

from resources.auth import LoginResource
from resources.meta import (
    CacheClearResource,
    CacheStatsResource,
    HealthResource,
    IndexResource,
)
from resources.users import (
    UserListResource,
    UserLookupsResource,
    UserResource,
)
from resources.weather import CurrentWeatherResource, ForecastResource


def register_resources(api: Api) -> None:
    api.add_resource(IndexResource, "/")
    api.add_resource(HealthResource, "/health")
    api.add_resource(LoginResource, "/auth/login")

    api.add_resource(UserListResource, "/users")
    api.add_resource(UserResource, "/users/<string:username>")
    api.add_resource(
        UserLookupsResource, "/users/<string:username>/lookups"
    )

    api.add_resource(CurrentWeatherResource, "/weather/<string:city>")
    api.add_resource(ForecastResource, "/forecast/<string:city>")

    api.add_resource(CacheStatsResource, "/cache/stats")
    api.add_resource(CacheClearResource, "/cache")
