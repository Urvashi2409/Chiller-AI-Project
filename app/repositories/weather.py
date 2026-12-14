from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.core import constants
from app.models.regular.site import Site
from app.models.hypertables.weather_reading import WeatherReading


async def active_sites(db):
    return (await db.execute(
        select(Site.site_id, Site.latitude, Site.longitude).where(Site.status == constants.ACTIVE)
    )).all()


async def store_observations(db, records):
    if not records:
        return set()
    statement = insert(WeatherReading).values(records).on_conflict_do_nothing().returning(
        WeatherReading.site_id, WeatherReading.source, WeatherReading.timestamp
    )
    return set((await db.execute(statement)).tuples())
