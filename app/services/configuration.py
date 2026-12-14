from fastapi.encoders import jsonable_encoder

from app.core import constants
from app.core.database import utcnow
from app.core.exceptions import APIError
from app.repositories import chillers, events


async def get_site(db, site_id):
    site = await chillers.site_by_id(db, site_id)
    if site is None:
        raise APIError(404, constants.ERROR_SITE_NOT_FOUND, "The requested site does not exist.")
    return site


async def get_chiller(db, chiller_id, *, lock=False, active=False):
    chiller = await chillers.chiller_by_id(db, chiller_id, lock=lock)
    if chiller is None:
        raise APIError(404, constants.ERROR_CHILLER_NOT_FOUND, "The requested chiller does not exist.")
    if active and chiller.status != constants.ACTIVE:
        raise APIError(409, constants.ERROR_CHILLER_INACTIVE, "The requested chiller is inactive.")
    return chiller


async def create_site(db, payload):
    site = chillers.add_site(db, payload.model_dump())
    await db.commit()
    return site


async def update_site(db, site_id, payload):
    values = payload.model_dump(exclude_unset=True)
    if any(value is None for value in values.values()):
        raise APIError(422, constants.ERROR_NULL_FIELD, "Site fields cannot be set to null.")
    site = await get_site(db, site_id)
    for field, value in values.items():
        setattr(site, field, value)
    await db.commit()
    await db.refresh(site)
    return site


async def create_chiller(db, payload):
    await get_site(db, payload.site_id)
    chiller = chillers.add_chiller(db, payload.model_dump(exclude={"reason"}))
    await db.commit()
    return chiller


async def update_chiller(db, chiller_id, payload, actor):
    values = payload.model_dump(exclude_unset=True, exclude={"reason"})
    required = {"site_id", "name", "serial_number", "manufacturer", "model",
                "operating_limits", "expected_interval_seconds", "status"}
    if any(values[field] is None for field in values.keys() & required):
        raise APIError(422, constants.ERROR_NULL_FIELD, "Required chiller fields cannot be set to null.")
    if "site_id" in values:
        await get_site(db, values["site_id"])
    chiller = await get_chiller(db, chiller_id, lock=True)
    previous = chiller.configuration_version
    changes = []
    timestamp = utcnow()
    for field, value in values.items():
        old = getattr(chiller, field)
        if old != value:
            setattr(chiller, field, value)
            changes.append(dict(
                timestamp=timestamp, entity_type=constants.CHILLER_ENTITY, entity_id=chiller_id,
                chiller_id=chiller_id, changed_by=actor, changed_field=field,
                old_value=jsonable_encoder(old), new_value=jsonable_encoder(value),
                previous_version=previous, new_version=previous + 1, reason=payload.reason,
            ))
    if changes:
        chiller.configuration_version += 1
        events.add_configuration_events(db, changes)
    await db.commit()
    await db.refresh(chiller)
    return chiller
