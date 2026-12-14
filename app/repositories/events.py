import logging
from sqlalchemy.dialects.postgresql import insert

from app.core import constants
from app.core.exceptions import APIError
from app.models.hypertables.configuration_event import ConfigurationEvent
from app.models.hypertables.controller_event import ControllerEvent
from app.models.hypertables.data_quality_event import DataQualityEvent

logger = logging.getLogger(__name__)


async def store_event(db, model, values):
    statement = insert(model).values(**values).on_conflict_do_nothing().returning(model.event_id)
    inserted = await db.scalar(statement)
    if inserted is not None:
        return False
    existing = await db.get(model, (values["event_id"], values["timestamp"]))
    if existing is None or any(getattr(existing, field) != value for field, value in values.items()):
        logger.warning("event_conflict table=%s", model.__tablename__)
        raise APIError(409, constants.ERROR_EVENT_CONFLICT, "An event with this identity has different data.")
    logger.info("event_duplicate table=%s", model.__tablename__)
    return True


async def controller_by_key(db, event_id, timestamp):
    return await db.get(ControllerEvent, (event_id, timestamp))


def add_configuration_events(db, events):
    db.add_all(ConfigurationEvent(**event) for event in events)


async def add_quality_events(db, events, *, deduplicate=False):
    if events:
        fields = set().union(*(event.keys() for event in events))
        rows = [{field: event.get(field) for field in fields} for event in events]
        statement = insert(DataQualityEvent).values(rows)
        if deduplicate:
            statement = statement.on_conflict_do_nothing()
        await db.execute(statement)
