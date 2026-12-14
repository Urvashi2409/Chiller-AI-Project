import logging
from uuid import NAMESPACE_URL, uuid5

from app.core import constants
from app.core.config import settings
from app.core.database import utcnow
from app.core.exceptions import APIError
from app.repositories import chillers, events, readings
from app.schemas.chiller_reading import ChillerReadingResponse
from app.services.data_quality import quality_issue

logger = logging.getLogger(__name__)


def reading_flags(values):
    flags = []
    if values["physics_version"] is None:
        flags.append((constants.INCOMPLETE_PHYSICS, "physics_version", "Physics version is missing."))
    metrics = set(values) - {"chiller_id", "timestamp", "physics_version"}
    if all(values[field] is None for field in metrics):
        flags.append((constants.INCOMPLETE_PHYSICS, None, "Reading contains no measurements or operating state."))
    for field in ("runtime_hours", "cumulative_energy_kwh"):
        value = values[field]
        if value is not None and value < 0:
            flags.append((constants.INVALID_PHYSICAL_VALUE, field, f"{field} must be nonnegative."))
    return flags


async def ingest_readings(db, payloads):
    if len(payloads) > settings.batch_limit:
        raise APIError(413, constants.ERROR_BATCH_TOO_LARGE, "The configured batch limit was exceeded.")
    assets = await chillers.reading_assets(db, {item.chiller_id for item in payloads})
    unique = {}
    keys = []
    for payload in payloads:
        values = payload.model_dump()
        asset = assets.get(payload.chiller_id)
        if asset is None:
            raise APIError(404, constants.ERROR_CHILLER_NOT_FOUND, "The requested chiller does not exist.")
        if asset.status != constants.ACTIVE:
            raise APIError(409, constants.ERROR_CHILLER_INACTIVE, "The requested chiller is inactive.")
        key = payload.chiller_id, payload.timestamp
        if key in unique and unique[key] != values:
            logger.warning("conflicting_batch_reading")
            raise APIError(409, constants.READING_CONFLICT, "The batch contains conflicting readings.")
        unique[key] = values
        keys.append(key)

    rows, issues, statuses = [], {}, {}
    now = utcnow()
    for key in sorted(unique):
        values = unique[key]
        site_id = assets[key[0]].site_id
        flags = reading_flags(values)
        status = constants.QUALITY_SUSPECT if any(flag[0] == constants.INVALID_PHYSICAL_VALUE for flag in flags) else (
            constants.QUALITY_PARTIAL if flags else constants.QUALITY_VALID
        )
        statuses[key] = status
        rows.append(dict(
            values, site_id=site_id, quality_status=status, received_at=now,
            quality_flags=[{"code": code, "field": field} for code, field, _ in flags],
        ))
        issues[key] = [
            quality_issue(now, constants.PHYSICS_SOURCE, code, message, chiller_id=key[0], site_id=site_id,
                          affected_field=field, reading_timestamp=key[1],
                          received_value=values.get(field),
                          expected_value='nonnegative' if code == 'INVALID_PHYSICAL_VALUE' else None)
            for code, field, message in flags
        ]

    inserted = await readings.store_readings(db, rows)
    conflicts = []
    existing = await readings.existing_readings(db, unique.keys() - inserted)
    for key, row in existing.items():
        if any(getattr(row, field) != value for field, value in unique[key].items()):
            conflicts.append((key, row.site_id))
        statuses[key] = row.quality_status
    if conflicts:
        await db.rollback()
        conflict_events = []
        for (chiller_id, timestamp), site_id in conflicts:
            issue_id = uuid5(NAMESPACE_URL, f"chiller-reading-conflict:{chiller_id}:{timestamp.isoformat()}")
            conflict_events.append(quality_issue(
                timestamp, constants.PHYSICS_SOURCE, constants.READING_CONFLICT, "An existing reading has different values.",
                issue_id=issue_id, event_id=issue_id, chiller_id=chiller_id,
                site_id=site_id, reading_timestamp=timestamp,
            ))
        await events.add_quality_events(db, conflict_events, deduplicate=True)
        await db.commit()
        logger.warning("conflicting_readings count=%d", len(conflicts))
        raise APIError(409, constants.READING_CONFLICT, "An existing reading has different values.")
    await events.add_quality_events(db, [issue for key in inserted for issue in issues[key]])
    await db.commit()
    remaining = set(inserted)
    results = []
    for key in keys:
        results.append(ChillerReadingResponse(
            chiller_id=key[0], timestamp=key[1], quality_status=statuses[key],
            duplicate=key not in remaining,
        ))
        remaining.discard(key)
    if len(inserted) != len(keys):
        logger.info("duplicate_readings count=%d", len(keys) - len(inserted))
    return results
