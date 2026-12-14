from sqlalchemy import text


async def check_database(db):
    await db.execute(text("SELECT 1"))
