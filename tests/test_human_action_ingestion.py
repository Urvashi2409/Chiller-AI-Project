from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models import Chiller, FaultVerificationEvent, HumanActionEvent
from conftest import MACHINE, csrf, login
from test_controller_ingestion import URL, controller_payload

pytestmark = pytest.mark.asyncio


async def test_human_action_uses_session_identity(integration):
    fx = integration
    headers = csrf(await login(fx.client, "TECHNICIAN"))
    path = f"/api/v1/chillers/{fx.chiller_id}/actions"
    payload = {"event_id": str(uuid4()), "action_id": str(uuid4()),
               "timestamp": fx.reading["timestamp"], "action_type": "INSPECTION", "status": "COMPLETED"}
    invalid = await fx.client.post(path, headers=headers, json={**payload, "recorded_by": str(fx.users["ADMIN"])})
    assert invalid.status_code == 422
    created = await fx.client.post(path, headers=headers, json=payload)
    assert created.status_code == 201, created.text
    assert (await fx.client.post(path, headers=headers, json=payload)).status_code == 200
    async with fx.sessions() as db:
        event = await db.scalar(select(HumanActionEvent))
        assert event.recorded_by == event.performed_by == fx.users["TECHNICIAN"]


async def test_fault_verification_checks_controller_chiller(integration):
    fx = integration
    controller = await fx.client.post(URL, headers=MACHINE, json=controller_payload(fx.reading))
    assert controller.status_code == 201, controller.text
    headers = csrf(await login(fx.client, "TECHNICIAN"))
    payload = {
        "event_id": str(uuid4()), "timestamp": fx.reading["timestamp"],
        "related_controller_event_id": controller.json()["event_id"],
        "related_controller_event_timestamp": controller.json()["timestamp"],
        "suspected_fault": "Obstruction", "confirmed_fault": "Obstruction",
        "verification_status": "VERIFIED",
    }
    another = uuid4()
    async with fx.sessions.begin() as db:
        db.add(Chiller(chiller_id=another, site_id=fx.site_id, name="Other", serial_number="SN-3",
                       model="Two", manufacturer="Example"))
    assert (await fx.client.post(f"/api/v1/chillers/{another}/fault-verifications",
                                 headers=headers, json=payload)).status_code == 422
    response = await fx.client.post(f"/api/v1/chillers/{fx.chiller_id}/fault-verifications",
                                    headers=headers, json=payload)
    assert response.status_code == 201, response.text
    async with fx.sessions() as db:
        assert (await db.scalar(select(FaultVerificationEvent))).verified_by == fx.users["TECHNICIAN"]
