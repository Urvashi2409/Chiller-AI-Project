from datetime import UTC, datetime

from app.core import constants
from app.schemas.weather_reading import Observation


def provider_time(raw):
    instant = datetime.fromisoformat(raw)
    return instant.replace(tzinfo=UTC) if instant.tzinfo is None else instant.astimezone(UTC)


async def fetch_observation(client, site, source, now):
    params = {"latitude": site.latitude, "longitude": site.longitude, "timezone": "GMT"}
    if source == constants.OPEN_METEO_WEATHER:
        response = await client.get(constants.OPEN_METEO_FORECAST_URL, params={
            **params, "current": ",".join(constants.OPEN_METEO_WEATHER_FIELDS),
            "temperature_unit": "celsius", "wind_speed_unit": "kmh", "precipitation_unit": "mm",
        })
        response.raise_for_status()
        block = response.json()["current"]
        return Observation(source=source, timestamp=provider_time(block["time"]), **{
            field: block.get(provider_key) for provider_key, field in constants.OPEN_METEO_WEATHER_FIELDS.items()
        })
    response = await client.get(constants.OPEN_METEO_AIR_QUALITY_URL, params={
        **params, "hourly": ",".join(constants.OPEN_METEO_AIR_FIELDS), "past_hours": 3, "forecast_hours": 1,
    })
    response.raise_for_status()
    block = response.json()["hourly"]
    times = [provider_time(raw) for raw in block["time"]]
    index = max((i for i, instant in enumerate(times) if instant <= now), key=times.__getitem__)
    return Observation(source=source, timestamp=times[index], **{
        field: block[field][index] if block.get(field) is not None else None for field in constants.OPEN_METEO_AIR_FIELDS
    })
