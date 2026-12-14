from datetime import timedelta

import pytest
from sqlalchemy import select, update

from app.core import constants
from app.core.database import utcnow
from app.core.security import token_hash
from app.models import UserSession
from conftest import csrf, login

pytestmark = pytest.mark.asyncio


async def test_login_logout_and_hashed_session(integration):
    fx = integration
    response = await login(fx.client)
    headers = csrf(response)
    token = fx.client.cookies[constants.SESSION_COOKIE]
    assert token not in response.text
    assert "httponly" in response.headers["set-cookie"].lower()
    assert "secure" in response.headers["set-cookie"].lower()
    async with fx.sessions() as db:
        row = await db.scalar(select(UserSession))
        assert row.token_hash == token_hash(token)
    assert (await fx.client.get("/api/v1/auth/me")).status_code == 200
    assert (await fx.client.post("/api/v1/auth/logout", headers=headers)).status_code == 200
    fx.client.cookies.set(constants.SESSION_COOKIE, token)
    assert (await fx.client.get("/api/v1/auth/me")).status_code == 401
    async with fx.sessions() as db:
        assert (await db.scalar(select(UserSession))).revoked_at is not None


async def test_inactive_and_invalid_credentials(integration):
    failed = await login(integration.client, password="incorrect")
    inactive = await login(integration.client, "INACTIVE")
    missing = await login(integration.client, "UNKNOWN")
    assert failed.status_code == inactive.status_code == missing.status_code == 401
    assert failed.json() == inactive.json() == missing.json()


async def test_expired_session(integration):
    fx = integration
    csrf(await login(fx.client))
    async with fx.sessions.begin() as db:
        now = utcnow()
        await db.execute(update(UserSession).values(
            created_at=now - timedelta(hours=2), expires_at=now - timedelta(hours=1)
        ))
    assert (await fx.client.get("/api/v1/auth/me")).status_code == 401


async def test_password_change_revokes_session(integration):
    fx = integration
    headers = csrf(await login(fx.client))
    fx.client.cookies.clear()
    csrf(await login(fx.client, "TECHNICIAN"))
    old_token = fx.client.cookies[constants.SESSION_COOKIE]
    fx.client.cookies.clear()
    headers = csrf(await login(fx.client))
    response = await fx.client.patch(f"/api/v1/users/{fx.users['TECHNICIAN']}", headers=headers,
                                     json={"password": "A new technician password"})
    assert response.status_code == 200, response.text
    fx.client.cookies.clear()
    fx.client.cookies.set(constants.SESSION_COOKIE, old_token)
    assert (await fx.client.get("/api/v1/auth/me")).status_code == 401


async def test_login_rate_limit(integration):
    fx = integration
    for _ in range(10):
        assert (await login(fx.client, "UNKNOWN", password="incorrect")).status_code == 401
    assert (await login(fx.client)).status_code == 429
