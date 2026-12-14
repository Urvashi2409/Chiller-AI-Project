from datetime import datetime
from uuid import UUID, uuid4
from pydantic import JsonValue

from sqlalchemy import desc, DateTime, ForeignKey, Index, Integer, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ConfigurationEvent(Base):
    __tablename__ = "configuration_events"
    __table_args__ = (
        Index("ix_configuration_events_time", desc("timestamp")),
        Index("ix_configuration_events_chiller_time", "chiller_id", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    entity_type: Mapped[str] = mapped_column(String(255))
    entity_id: Mapped[UUID] = mapped_column(Uuid)
    chiller_id: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("chillers.chiller_id"))
    changed_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.user_id"))
    changed_field: Mapped[str] = mapped_column(String(255))
    old_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    new_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    previous_version: Mapped[int] = mapped_column(Integer)
    new_version: Mapped[int] = mapped_column(Integer)
    reason: Mapped[str | None] = mapped_column(Text)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
