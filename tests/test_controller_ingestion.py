import pytest
from sqlalchemy import select

from app.models import ControllerEvent
from conftest import MACHINE

pytestmark = pytest.mark.asyncio
URL = "/api/v1/ingestion/controller-events"


def controller_payload(reading):
    return {
        "chiller_id": reading["chiller_id"], "timestamp": reading["timestamp"],
        "source": "BMS", "source_event_id": "example-1", "event_type": "ALARM",
        "metadata": {"gateway": "test"},
    }


async def test_controller_identity_and_conflict(integration):
    fx = integration
    payload = controller_payload(fx.reading)
    created = await fx.client.post(URL, headers=MACHINE, json=payload)
    assert created.status_code == 201, created.text
    retry = await fx.client.post(URL, headers=MACHINE, json=payload)
    assert retry.status_code == 200
    assert retry.json()["event_id"] == created.json()["event_id"]
    conflict = await fx.client.post(URL, headers=MACHINE, json={**payload, "alarm_code": "new"})
    assert conflict.status_code == 409
    async with fx.sessions() as db:
        event = await db.scalar(select(ControllerEvent))
        assert event.event_metadata == payload["metadata"]
