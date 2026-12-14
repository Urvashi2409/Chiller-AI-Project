from sqlalchemy import select, tuple_
from sqlalchemy.dialects.postgresql import insert

from app.models.hypertables.chiller_reading import ChillerReading


async def store_readings(db, values):
    statement = insert(ChillerReading).values(values).on_conflict_do_nothing()
    inserted = set((await db.execute(
        statement.returning(ChillerReading.chiller_id, ChillerReading.timestamp)
    )).tuples())
    return inserted


async def existing_readings(db, keys):
    if not keys:
        return {}
    rows = await db.scalars(select(ChillerReading).where(
        tuple_(ChillerReading.chiller_id, ChillerReading.timestamp).in_(keys)
    ))
    return {(row.chiller_id, row.timestamp): row for row in rows}
