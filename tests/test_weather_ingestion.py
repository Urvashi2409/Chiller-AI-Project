from datetime import timedelta
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import select

from app.core import constants
from app.core.database import utcnow
from app.integrations import open_meteo
from app.models import WeatherReading
from app.services.ingestion.weather_ingestion import refresh_weather


def mock_transport(now, *, fail_weather=False):
    oldest = (now - timedelta(hours=1)).isoformat(timespec="minutes")
    current = now.isoformat(timespec="minutes")

    def respond(request):
        if request.url.host == "api.open-meteo.com":
            if fail_weather:
                return httpx.Response(429)
            return httpx.Response(200, json={"current": {"time": current, "temperature_2m": 24}})
        return httpx.Response(200, json={"hourly": {"time": [oldest], "pm10": [18]}})

    return httpx.MockTransport(respond)


@pytest.mark.asyncio
async def test_provider_timestamps_and_missing_fields():
    now = utcnow()
    async with httpx.AsyncClient(transport=mock_transport(now)) as client:
        site = SimpleNamespace(latitude=12, longitude=75)
        weather = await open_meteo.fetch_observation(client, site, constants.OPEN_METEO_WEATHER, now)
        air = await open_meteo.fetch_observation(client, site, constants.OPEN_METEO_AIR_QUALITY, now)
    assert weather.temperature == 24 and weather.pm10 is None
    assert air.temperature is None and air.pm10 == 18
    assert weather.timestamp - air.timestamp == timedelta(hours=1)


@pytest.mark.asyncio
async def test_weather_persistence_partial_failure_and_duplicate(integration):
    now = utcnow()
    async with (
        httpx.AsyncClient(transport=mock_transport(now, fail_weather=True)) as bad,
        httpx.AsyncClient(transport=mock_transport(now)) as good,
        integration.sessions() as db,
    ):
        partial = await refresh_weather(db, bad)
        assert partial.failures == partial.stored == 1
        retry = await refresh_weather(db, good)
        assert retry.duplicates == retry.stored == 1
        rows = list(await db.scalars(select(WeatherReading)))
        assert {row.source for row in rows} == {constants.OPEN_METEO_WEATHER, constants.OPEN_METEO_AIR_QUALITY}
