import asyncio
import json
from uuid import UUID

from sqlalchemy.dialects.postgresql import insert

from app.core import constants
from app.core.database import Session, engine, utcnow
from app.models.regular.chiller import Chiller
from app.models.regular.site import Site


async def main():
    site_id = UUID(constants.SEED_SITE_ID)
    chiller_id = UUID(constants.SEED_CHILLER_ID)
    try:
        async with Session.begin() as db:
            await db.execute(insert(Site).values(
                site_id=site_id, name="Sample Site", address="Sample Plant",
                latitude=19.076, longitude=72.8777, timezone="Asia/Kolkata",
            ).on_conflict_do_nothing(index_elements=[Site.site_id]))
            await db.execute(insert(Chiller).values(
                chiller_id=chiller_id, site_id=site_id, name="Sample Chiller",
                serial_number="CHILLER-DEMO-001", manufacturer="Sample", model="Demo",
            ).on_conflict_do_nothing(index_elements=[Chiller.chiller_id]))
        print(json.dumps({
            "chiller_id": str(chiller_id), "timestamp": utcnow().isoformat(),
            "physics_version": "1.0", "tei": 12.5, "teo": 7.0, "cop": 4.5,
            "power_kw": 42.0, "operating_status": "RUNNING",
        }))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
