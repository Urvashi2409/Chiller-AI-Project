from datetime import UTC, datetime

from app.schemas.weather_reading import Observation

WEATHER = "OPEN_METEO_WEATHER"
AIR_QUALITY = "OPEN_METEO_AIR_QUALITY"
WEATHER_FIELDS = {
    "temperature_2m": "temperature",
    "relative_humidity_2m": "relative_humidity",
    "wet_bulb_temperature_2m": "wet_bulb_temperature",
    "surface_pressure": "surface_pressure",
    "wind_speed_10m": "wind_speed",
    "wind_direction_10m": "wind_direction",
    "wind_gusts_10m": "wind_gust",
    "visibility": "visibility",
    "precipitation": "precipitation",
    "weather_code": "weather_code",
}
AIR_FIELDS = ("dust", "pm10", "pm2_5")


def provider_time(raw):
    instant = datetime.fromisoformat(raw)
    return instant.replace(tzinfo=UTC) if instant.tzinfo is None else instant.astimezone(UTC)


async def fetch_observation(client, site, source, now):
    params = {"latitude": site.latitude, "longitude": site.longitude, "timezone": "GMT"}
    if source == WEATHER:
        response = await client.get("https://api.open-meteo.com/v1/forecast", params={
            **params, "current": ",".join(WEATHER_FIELDS),
            "temperature_unit": "celsius", "wind_speed_unit": "kmh", "precipitation_unit": "mm",
        })
        response.raise_for_status()
        block = response.json()["current"]
        return Observation(source=source, timestamp=provider_time(block["time"]), **{
            field: block.get(provider_key) for provider_key, field in WEATHER_FIELDS.items()
        })
    response = await client.get("https://air-quality-api.open-meteo.com/v1/air-quality", params={
        **params, "hourly": ",".join(AIR_FIELDS), "past_hours": 3, "forecast_hours": 1,
    })
    response.raise_for_status()
    block = response.json()["hourly"]
    times = [provider_time(raw) for raw in block["time"]]
    index = max((i for i, instant in enumerate(times) if instant <= now), key=times.__getitem__)
    return Observation(source=source, timestamp=times[index], **{
        field: block[field][index] if block.get(field) is not None else None for field in AIR_FIELDS
    })
