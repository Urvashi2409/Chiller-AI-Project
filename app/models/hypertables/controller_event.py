from datetime import datetime
from uuid import UUID, uuid4
from pydantic import JsonValue

from sqlalchemy import desc, DateTime, ForeignKey, Index, String, Text, UniqueConstraint, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ControllerEvent(Base):
    __tablename__ = "controller_events"
    __table_args__ = (
        Index("ix_controller_events_time", desc("timestamp")),
        UniqueConstraint("chiller_id", "source", "source_event_id", "timestamp"),
        Index("ix_controller_events_chiller_time", "chiller_id", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    chiller_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("chillers.chiller_id"))
    source_event_id: Mapped[str] = mapped_column(String(255))
    event_type: Mapped[str] = mapped_column(String(255))
    event_code: Mapped[str | None] = mapped_column(String(255))
    component: Mapped[str | None] = mapped_column(String(255))
    alarm_code: Mapped[str | None] = mapped_column(String(255))
    severity: Mapped[str | None] = mapped_column(String(255))
    triggered_by: Mapped[str | None] = mapped_column(String(255))
    old_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    new_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    reason: Mapped[str | None] = mapped_column(Text)
    execution_status: Mapped[str | None] = mapped_column(String(255))
    correlation_id: Mapped[str | None] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(String(255))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    event_metadata: Mapped[JsonValue | None] = mapped_column("metadata", JSONB(none_as_null=True))
