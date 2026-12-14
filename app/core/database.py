from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends
from sqlalchemy import DateTime, func, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.core.config import settings


def utcnow():
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class AuditColumns:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


engine = create_async_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_pre_ping=True,
    hide_parameters=True,
    connect_args={"server_settings": {"timezone": "UTC"}},
)
Session = async_sessionmaker(engine, expire_on_commit=False)


async def database():
    async with Session() as session:
        yield session


DB = Annotated[AsyncSession, Depends(database)]


async def try_job_lock(db, key: int) -> bool:
    return await db.scalar(text("SELECT pg_try_advisory_xact_lock(:key)"), {"key": key})
