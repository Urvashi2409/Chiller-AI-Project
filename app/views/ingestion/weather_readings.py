from fastapi import APIRouter, Request

from app.core.database import DB
from app.core.dependencies import Admin
from app.schemas.weather_reading import WeatherRefreshResponse
from app.services.ingestion.weather_ingestion import refresh_weather

router = APIRouter(prefix="/ingestion/weather", tags=["Weather Ingestion"])


@router.post("/refresh", response_model=WeatherRefreshResponse)
async def refresh(request: Request, admin: Admin, db: DB):
    """Fetch the latest weather and air-quality model data."""
    return await refresh_weather(db, request.app.state.http)
