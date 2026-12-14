import os
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings
from app.core.database import Base, database, utcnow
from app.core.security import hash_password
from app.main import app
from app.models import Chiller, Site, User
from app.services.auth.authentication import _attempts

ORIGIN = "http://localhost:8000"
PASSWORD = "test suite correct horse"
MACHINE = {"X-Ingestion-Secret": "integration-test-secret"}


@pytest_asyncio.fixture
async def integration(monkeypatch):
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to a migrated, disposable TimescaleDB database")
    if not (make_url(url).database or "").endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must name a dedicated database ending in _test")
    engine = create_async_engine(url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    async def test_db():
        async with sessions() as db:
            yield db

    monkeypatch.setattr(settings, "allowed_origins", ORIGIN)
    monkeypatch.setattr(settings, "ingestion_secret", SecretStr(MACHINE["X-Ingestion-Secret"]))
    monkeypatch.setattr(settings, "cookie_secure", True)
    _attempts.clear()
    app.dependency_overrides[database] = test_db
    try:
        async with sessions.begin() as db:
            hypertables = await db.scalar(text(
                "SELECT count(*) FROM timescaledb_information.hypertables WHERE hypertable_schema = 'public'"
            ))
            assert hypertables == 7
            await db.execute(text("TRUNCATE " + ", ".join(Base.metadata.tables)))
            site_id, chiller_id = uuid4(), uuid4()
            db.add(Site(site_id=site_id, name="Plant", address="1 Main", latitude=12,
                        longitude=75, timezone="UTC"))
            await db.flush()
            db.add(Chiller(chiller_id=chiller_id, site_id=site_id, name="CH-1",
                           serial_number="SN-1", model="One", manufacturer="Example"))
            password_hash = await hash_password(PASSWORD)
            people = {role: uuid4() for role in ("ADMIN", "TECHNICIAN", "VIEWER", "INACTIVE")}
            db.add_all(User(
                user_id=user_id, name=role, email=f"{role.lower()}@example.com",
                role=role if role != "INACTIVE" else "VIEWER", password_hash=password_hash,
                status="INACTIVE" if role == "INACTIVE" else "ACTIVE",
            ) for role, user_id in people.items())
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),
                                     base_url="https://localhost:8000") as client:
            yield SimpleNamespace(
                client=client, sessions=sessions, chiller_id=chiller_id, site_id=site_id,
                users=people, reading={
                    "chiller_id": str(chiller_id), "timestamp": utcnow().isoformat(),
                    "physics_version": "1.0", "tei": 12.5, "teo": 7, "cop": 4.5,
                },
            )
    finally:
        app.dependency_overrides.pop(database, None)
        await engine.dispose()


async def login(client, role="ADMIN", password=PASSWORD):
    return await client.post("/api/v1/auth/login", headers={"Origin": ORIGIN}, json={
        "email": f"{role.lower()}@example.com", "password": password,
    })


def csrf(response, origin=ORIGIN):
    assert response.status_code == 200, response.text
    return {"Origin": origin, "X-CSRF-Token": response.json()["csrf_token"]}
