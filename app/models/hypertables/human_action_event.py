from datetime import datetime
from uuid import UUID, uuid4
from pydantic import JsonValue

from sqlalchemy import desc, DateTime, ForeignKey, Index, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class HumanActionEvent(Base):
    __tablename__ = "human_action_events"
    __table_args__ = (
        Index("ix_human_action_events_time", desc("timestamp")),
        Index("ix_human_action_events_chiller_time", "chiller_id", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    action_id: Mapped[UUID] = mapped_column(Uuid)
    chiller_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("chillers.chiller_id"))
    performed_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.user_id"))
    recorded_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.user_id"))
    action_type: Mapped[str] = mapped_column(String(255))
    component: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(255))
    reason: Mapped[str | None] = mapped_column(Text)
    observations: Mapped[str | None] = mapped_column(Text)
    old_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    new_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    attachments: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    source: Mapped[str] = mapped_column(String(255))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    event_metadata: Mapped[JsonValue | None] = mapped_column("metadata", JSONB(none_as_null=True))
