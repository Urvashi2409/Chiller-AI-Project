from app.core import constants
from app.core.database import Session, try_job_lock
from app.repositories.sessions import purge_expired
from app.services.data_quality import monitor_transmissions
from app.services.ingestion.weather_ingestion import refresh_weather


async def weather_job(client):
    async with Session() as db:
        await refresh_weather(db, client)


async def monitor_job():
    async with Session() as db:
        await monitor_transmissions(db)


async def cleanup_job():
    async with Session.begin() as db:
        if await try_job_lock(db, constants.CLEANUP_LOCK):
            await purge_expired(db)
