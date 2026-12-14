import asyncio

from alembic import context

import app.models
from app.core.config import settings
from app.core.database import Base, engine


def migrate(connection=None):
    context.configure(
        connection=connection,
        url=settings.database_url if connection is None else None,
        target_metadata=Base.metadata,
        literal_binds=connection is None,
    )
    with context.begin_transaction():
        context.run_migrations()


async def online():
    async with engine.connect() as connection:
        await connection.run_sync(migrate)
    await engine.dispose()


if context.is_offline_mode():
    migrate()
else:
    asyncio.run(online())
