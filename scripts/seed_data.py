import asyncio
import json
from uuid import UUID

from app.core.database import Session, engine, utcnow
from app.models.chiller import Chiller
from app.models.site import Site
from sqlalchemy.dialects.postgresql import insert

SITE = UUID("f97a2e03-6780-4539-bd40-feca76f41840")
CHILLER = UUID("b410f46c-fda4-4161-b44e-6a028b172882")


async def main():
    try:
        async with Session.begin() as db:
            await db.execute(insert(Site).values(
                site_id=SITE, name="Sample Site", address="Sample Plant",
                latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata",
            ).on_conflict_do_nothing(index_elements=[Site.site_id]))
            await db.execute(insert(Chiller).values(
                chiller_id=CHILLER, site_id=SITE, name="Sample Chiller",
                serial_number="CHILLER-DEMO-001", manufacturer="Sample", model="Demo",
            ).on_conflict_do_nothing(index_elements=[Chiller.chiller_id]))
        print(json.dumps({
            "chiller_id": str(CHILLER), "timestamp": utcnow().isoformat(),
            "physics_version": "1.0", "tei": 12.5, "teo": 7.0, "cop": 4.5,
            "power_kw": 42.0, "operating_status": "RUNNING",
        }))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
