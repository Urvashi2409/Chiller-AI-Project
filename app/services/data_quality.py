from datetime import timedelta
from uuid import uuid4

from app.core import constants
from app.core.config import settings
from app.core.database import try_job_lock, utcnow
from app.repositories.data_quality import transmission_state
from app.repositories.events import add_quality_events


def quality_issue(timestamp, source, issue_type, description, **details):
    return {
        "event_id": uuid4(), "issue_id": uuid4(), "timestamp": timestamp,
        "source": source, "issue_type": issue_type, "description": description,
        "status": constants.ISSUE_OPEN, "severity": constants.ISSUE_WARNING, **details,
    }


async def monitor_transmissions(db):
    async with db.begin():
        if not await try_job_lock(db, constants.MONITOR_LOCK):
            return
        now = utcnow()
        changes = []
        for state in await transmission_state(db):
            interval = timedelta(seconds=state.expected_interval_seconds,
                                 minutes=settings.data_quality_grace_minutes)
            overdue = (state.last_reading or state.created_at) + interval < now
            if state.status == constants.ISSUE_OPEN:
                if overdue or state.last_reading is None or (
                    state.reading_at_open is not None and state.last_reading <= state.reading_at_open
                ):
                    continue
                details = dict(
                    issue_id=state.issue_id, status=constants.ISSUE_RESOLVED,
                    description="Transmission resumed. Historical gaps may remain.",
                )
            elif overdue:
                details = dict(description="Reading overdue for the configured interval.")
            else:
                continue
            description = details.pop("description")
            changes.append(quality_issue(
                now, constants.TRANSMISSION_SOURCE, constants.MISSING_DATA, description,
                chiller_id=state.chiller_id, site_id=state.site_id,
                reading_timestamp=state.last_reading, **details,
            ))
        await add_quality_events(db, changes)
