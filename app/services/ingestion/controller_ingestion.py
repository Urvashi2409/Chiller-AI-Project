import json
from uuid import NAMESPACE_URL, uuid5

from app.models.hypertables.controller_event import ControllerEvent
from app.repositories.events import store_event
from app.schemas.common import EventResponse
from app.services.configuration import get_chiller


async def ingest_controller(db, payload):
    await get_chiller(db, payload.chiller_id, active=True)
    identity = json.dumps([str(payload.chiller_id), payload.source, payload.source_event_id])
    event_id = uuid5(NAMESPACE_URL, f"chiller-controller:{identity}")
    values = payload.model_dump(exclude={"metadata"})
    values.update(event_id=event_id, event_metadata=payload.metadata)
    duplicate = await store_event(db, ControllerEvent, values)
    await db.commit()
    return EventResponse(event_id=event_id, timestamp=payload.timestamp, duplicate=duplicate)
