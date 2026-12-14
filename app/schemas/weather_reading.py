from typing import Literal

from pydantic import BaseModel

from app.schemas.common import EventTime, Input


class Observation(Input):
    source: Literal["OPEN_METEO_WEATHER", "OPEN_METEO_AIR_QUALITY"]
    timestamp: EventTime
    temperature: float | None = None
    relative_humidity: float | None = None
    wet_bulb_temperature: float | None = None
    surface_pressure: float | None = None
    wind_speed: float | None = None
    wind_direction: float | None = None
    wind_gust: float | None = None
    dust: float | None = None
    pm10: float | None = None
    pm2_5: float | None = None
    visibility: float | None = None
    precipitation: float | None = None
    weather_code: int | None = None


class WeatherRefreshResponse(BaseModel):
    sites: int = 0
    stored: int = 0
    duplicates: int = 0
    failures: int = 0
    skipped: bool = False
