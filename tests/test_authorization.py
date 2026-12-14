from uuid import uuid4

import pytest
from sqlalchemy import select

from app.models import Chiller, ConfigurationEvent
from conftest import csrf, login

pytestmark = pytest.mark.asyncio


async def test_viewer_and_csrf(integration):
    fx = integration
    assert (await fx.client.get("/api/v1/sites")).status_code == 401
    headers = csrf(await login(fx.client, "VIEWER"))
    assert (await fx.client.get("/api/v1/sites")).status_code == 200
    assert (await fx.client.get("/api/v1/users")).status_code == 403
    assert (await fx.client.patch(f"/api/v1/chillers/{fx.chiller_id}",
                                 json={"name": "CH-2"}, headers=headers)).status_code == 403
    fx.client.cookies.clear()
    admin = await login(fx.client)
    assert (await fx.client.post("/api/v1/auth/logout")).json()["error"]["code"] == "INVALID_ORIGIN"
    bad = csrf(admin, origin="https://other.example")
    assert (await fx.client.post("/api/v1/auth/logout", headers=bad)).status_code == 403
    bad = csrf(admin)
    bad["X-CSRF-Token"] = "invalid"
    assert (await fx.client.post("/api/v1/auth/logout", headers=bad)).json()["error"]["code"] == "INVALID_CSRF"


async def test_configuration_versions_and_transaction_rollback(integration):
    fx = integration
    headers = csrf(await login(fx.client))
    url = f"/api/v1/chillers/{fx.chiller_id}"
    response = await fx.client.patch(url, json={"name": "West", "expected_interval_seconds": 900}, headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["configuration_version"] == 2
    duplicate = await fx.client.patch(url, json={"name": "West"}, headers=headers)
    assert duplicate.json()["configuration_version"] == 2
    async with fx.sessions.begin() as db:
        db.add(Chiller(chiller_id=uuid4(), site_id=fx.site_id, name="East", serial_number="SN-2",
                       model="Two", manufacturer="Example"))
    rejected = await fx.client.patch(url, json={"name": "Changed", "serial_number": "SN-2"}, headers=headers)
    assert rejected.status_code == 409
    async with fx.sessions() as db:
        rows = list(await db.scalars(select(ConfigurationEvent)))
        assert {(row.changed_field, row.new_version) for row in rows} == {
            ("name", 2), ("expected_interval_seconds", 2),
        }
        assert (await db.get(Chiller, fx.chiller_id)).name == "West"
