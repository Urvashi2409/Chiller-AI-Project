from datetime import timedelta

import pytest
from sqlalchemy import select, update

from app.core.database import utcnow
from app.models import Chiller, DataQualityEvent
from app.services.data_quality import monitor_transmissions
from conftest import MACHINE
from test_chiller_ingestion import URL


@pytest.mark.asyncio
async def test_missing_transmission_and_resolution(integration):
    fx = integration
    async with fx.sessions.begin() as db:
        await db.execute(update(Chiller).values(created_at=utcnow() - timedelta(hours=1)))
    async with fx.sessions() as db:
        await monitor_transmissions(db)
        await monitor_transmissions(db)
        issues = list(await db.scalars(select(DataQualityEvent)))
        assert [issue.status for issue in issues] == ["OPEN"]
    assert (await fx.client.post(URL, headers=MACHINE, json=fx.reading)).status_code == 201
    async with fx.sessions() as db:
        await monitor_transmissions(db)
        issues = list(await db.scalars(select(DataQualityEvent).order_by(DataQualityEvent.timestamp)))
        assert [issue.status for issue in issues] == ["OPEN", "RESOLVED"]
        assert issues[0].issue_id == issues[1].issue_id
