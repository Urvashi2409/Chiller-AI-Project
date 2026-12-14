import asyncio
import logging
import signal

import httpx
from apscheduler.events import EVENT_JOB_ERROR
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core import constants
from app.core.config import settings
from app.core.database import engine
from app.core.logging import configure_logging
from app.scheduler.jobs import cleanup_job, monitor_job, weather_job

logger = logging.getLogger(__name__)


def log_failure(event):
    logger.error("scheduled_job_failed job=%s error=%s", event.job_id, type(event.exception).__name__)


async def main():
    configure_logging()
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)
    scheduler = AsyncIOScheduler(timezone="UTC", job_defaults={"coalesce": True, "max_instances": 1})
    scheduler.add_listener(log_failure, EVENT_JOB_ERROR)
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(constants.HTTP_TIMEOUT_SECONDS, connect=constants.HTTP_CONNECT_TIMEOUT_SECONDS)) as client:
            scheduler.add_job(weather_job, "interval", id="weather", args=[client],
                              minutes=settings.weather_interval_minutes)
            scheduler.add_job(monitor_job, "interval", id="quality", minutes=settings.data_quality_interval_minutes)
            scheduler.add_job(cleanup_job, "interval", id="cleanup", hours=constants.SESSION_CLEANUP_HOURS)
            scheduler.start()
            try:
                await stop.wait()
            finally:
                scheduler.shutdown()
                await asyncio.sleep(0)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
