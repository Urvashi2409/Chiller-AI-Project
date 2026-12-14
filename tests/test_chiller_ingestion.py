import asyncio
from datetime import timedelta

import pytest
from sqlalchemy import func, select

from app.core.database import utcnow
from app.models import ChillerReading, DataQualityEvent
from conftest import MACHINE

pytestmark = pytest.mark.asyncio
URL = "/api/v1/ingestion/chiller-readings"


async def test_reading_and_duplicate(integration):
    fx = integration
    assert (await fx.client.post(URL, json=fx.reading)).status_code == 401
    results = await asyncio.gather(*(fx.client.post(URL, json=fx.reading, headers=MACHINE) for _ in range(2)))
    assert sorted(result.status_code for result in results) == [200, 201], [r.text for r in results]
    async with fx.sessions() as db:
        row = await db.scalar(select(ChillerReading))
        assert row.site_id == fx.site_id
        assert row.cop == 4.5


async def test_invalid_and_partial_readings(integration):
    fx = integration
    for values in ({"tei": "12.5"}, {"timestamp": "2024-01-01T00:00:00"},
                   {"timestamp": (utcnow() + timedelta(hours=1)).isoformat()}):
        response = await fx.client.post(URL, json={**fx.reading, **values}, headers=MACHINE)
        assert response.status_code == 422
    suspect = await fx.client.post(URL, json={**fx.reading, "runtime_hours": -1}, headers=MACHINE)
    assert suspect.status_code == 201, suspect.text
    assert suspect.json()["quality_status"] == "SUSPECT"


async def test_batch_conflict_rolls_back_new_rows(integration):
    fx = integration
    second = {**fx.reading, "timestamp": (utcnow() - timedelta(minutes=10)).isoformat()}
    batch = await fx.client.post(f"{URL}/batch", headers=MACHINE, json={"readings": [fx.reading, fx.reading]})
    assert batch.status_code == 201, batch.text
    assert [v["duplicate"] for v in batch.json()["readings"]] == [False, True]
    conflict = await fx.client.post(f"{URL}/batch", headers=MACHINE, json={
        "readings": [second, {**fx.reading, "cop": 99}],
    })
    assert conflict.status_code == 409, conflict.text
    async with fx.sessions() as db:
        rows = list(await db.scalars(select(ChillerReading)))
        assert [v.cop for v in rows] == [4.5]
        issue = await db.scalar(select(DataQualityEvent))
        assert issue.issue_type == "READING_CONFLICT"


async def test_batch_of_two_hundred_distinct_readings(integration):
    fx = integration
    now = utcnow()
    records = [{**fx.reading, "timestamp": (now - timedelta(minutes=i * 10)).isoformat()}
               for i in range(200)]
    response = await fx.client.post(f"{URL}/batch", headers=MACHINE, json={"readings": records})
    assert response.status_code == 201, response.text
    assert len(response.json()["readings"]) == 200
    async with fx.sessions() as db:
        assert await db.scalar(select(func.count()).select_from(ChillerReading)) == 200
