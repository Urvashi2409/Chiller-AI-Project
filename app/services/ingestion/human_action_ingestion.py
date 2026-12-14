from app.core import constants
from app.core.exceptions import APIError
from app.models.hypertables.human_action_event import HumanActionEvent
from app.repositories import events, users
from app.schemas.common import EventResponse
from app.services.configuration import get_chiller


async def ingest_action(db, chiller_id, payload, actor):
    await get_chiller(db, chiller_id)
    performer = payload.performed_by or actor
    if performer != actor and await users.by_id(db, performer) is None:
        raise APIError(422, constants.ERROR_UNKNOWN_PERFORMER, "The selected performer does not exist.")
    values = payload.model_dump(exclude={"metadata", "performed_by"})
    values.update(chiller_id=chiller_id, recorded_by=actor, performed_by=performer,
                  event_metadata=payload.metadata)
    duplicate = await events.store_event(db, HumanActionEvent, values)
    await db.commit()
    return EventResponse(event_id=payload.event_id, timestamp=payload.timestamp, duplicate=duplicate)
