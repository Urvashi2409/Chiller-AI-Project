import asyncio
import logging
from datetime import timedelta
from uuid import NAMESPACE_URL, uuid5

import httpx

from app.core import constants
from app.core.config import settings
from app.core.database import try_job_lock, utcnow
from app.integrations import open_meteo
from app.repositories import events, weather
from app.schemas.weather_reading import WeatherRefreshResponse
from app.services.data_quality import quality_issue

logger = logging.getLogger(__name__)


async def collect(client, semaphore, site, source, now):
    async with semaphore:
        try:
            return site.site_id, source, await open_meteo.fetch_observation(client, site, source, now)
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
            status = exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
            logger.warning("weather_fetch_failed site=%s source=%s error=%s status=%s",
                           site.site_id, source, type(exc).__name__, status)
            return site.site_id, source, None


async def refresh_weather(db, client):
    if not await try_job_lock(db, constants.WEATHER_LOCK):
        await db.rollback()
        return WeatherRefreshResponse(skipped=True)
    now = utcnow()
    sites = await weather.active_sites(db)
    semaphore = asyncio.Semaphore(settings.weather_concurrency)
    results = await asyncio.gather(*(
        collect(client, semaphore, site, source, now)
        for site in sites for source in (constants.OPEN_METEO_WEATHER, constants.OPEN_METEO_AIR_QUALITY)
    ))
    records, issues = [], []
    failures = 0
    for site_id, source, observation in results:
        if observation is None:
            failures += 1
            issues.append(quality_issue(now, source, constants.WEATHER_FETCH_FAILED,
                                        "The provider request failed or returned an invalid payload.", site_id=site_id))
            continue
        flags = {}
        metrics = observation.model_dump(exclude={"source", "timestamp"})
        if all(value is None for value in metrics.values()):
            flags[constants.WEATHER_EMPTY] = "The provider returned no usable measurements."
        if now - observation.timestamp > timedelta(minutes=settings.weather_stale_minutes):
            flags[constants.STALE_WEATHER] = "The provider timestamp exceeds the configured observation age."
        for code, description in flags.items():
            issue_id = uuid5(NAMESPACE_URL, f"{site_id}:{source}:{code}:{observation.timestamp.isoformat()}")
            issues.append(quality_issue(
                observation.timestamp, source, code, description, site_id=site_id,
                reading_timestamp=observation.timestamp, issue_id=issue_id, event_id=issue_id,
            ))
        records.append(dict(
            observation.model_dump(), site_id=site_id, collected_at=now,
            data_type=constants.MODELED_WEATHER, quality_status=constants.QUALITY_SUSPECT if flags else constants.QUALITY_VALID, quality_flags=list(flags),
        ))
    stored = await weather.store_observations(db, records)
    duplicates = len(records) - len(stored)
    if duplicates:
        logger.info("weather_observation_already_stored count=%d", duplicates)
    await events.add_quality_events(db, issues, deduplicate=True)
    await db.commit()
    return WeatherRefreshResponse(sites=len(sites), stored=len(stored), duplicates=duplicates, failures=failures)
