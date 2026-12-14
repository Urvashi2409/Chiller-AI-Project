from app.core import constants
from app.core.exceptions import APIError
from app.models.hypertables.fault_verification_event import FaultVerificationEvent
from app.repositories import events
from app.schemas.common import EventResponse
from app.services.configuration import get_chiller


async def verify_fault(db, chiller_id, payload, actor):
    await get_chiller(db, chiller_id)
    if payload.related_controller_event_id is not None:
        controller = await events.controller_by_key(
            db, payload.related_controller_event_id, payload.related_controller_event_timestamp
        )
        if controller is None or controller.chiller_id != chiller_id:
            raise APIError(422, constants.ERROR_INVALID_CONTROLLER_REFERENCE, "The event does not belong to this chiller.")
    values = payload.model_dump()
    values.update(chiller_id=chiller_id, verified_by=actor)
    duplicate = await events.store_event(db, FaultVerificationEvent, values)
    await db.commit()
    return EventResponse(event_id=payload.event_id, timestamp=payload.timestamp, duplicate=duplicate)
