from sqlalchemy import select, true

from app.core import constants
from app.models.regular.chiller import Chiller
from app.models.hypertables.chiller_reading import ChillerReading
from app.models.hypertables.data_quality_event import DataQualityEvent


async def transmission_state(db):
    latest_reading = (
        select(ChillerReading.timestamp)
        .where(ChillerReading.chiller_id == Chiller.chiller_id)
        .order_by(ChillerReading.timestamp.desc()).limit(1).lateral()
    )
    latest_issue = (
        select(DataQualityEvent.issue_id, DataQualityEvent.status, DataQualityEvent.reading_timestamp)
        .where(DataQualityEvent.chiller_id == Chiller.chiller_id,
               DataQualityEvent.source == constants.TRANSMISSION_SOURCE,
               DataQualityEvent.issue_type == constants.MISSING_DATA)
        .order_by(DataQualityEvent.timestamp.desc()).limit(1).lateral()
    )
    return (await db.execute(
        select(Chiller.chiller_id, Chiller.site_id, Chiller.created_at,
               Chiller.expected_interval_seconds, latest_reading.c.timestamp.label("last_reading"),
               latest_issue.c.issue_id, latest_issue.c.status, latest_issue.c.reading_timestamp.label("reading_at_open"))
        .select_from(Chiller)
        .outerjoin(latest_reading, true()).outerjoin(latest_issue, true())
        .where(Chiller.status == constants.ACTIVE)
    )).all()
