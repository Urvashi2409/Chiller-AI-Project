from datetime import datetime
from uuid import UUID, uuid4
from pydantic import JsonValue

from sqlalchemy import desc, CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class FaultVerificationEvent(Base):
    __tablename__ = "fault_verification_events"
    __table_args__ = (
        Index("ix_fault_verification_events_time", desc("timestamp")),
        CheckConstraint("(related_controller_event_id IS NULL) = (related_controller_event_timestamp IS NULL)", name="controller_reference_pair"),
        Index("ix_fault_verification_events_chiller_time", "chiller_id", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    chiller_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("chillers.chiller_id"))
    related_controller_event_id: Mapped[UUID | None] = mapped_column(Uuid)
    related_controller_event_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    suspected_fault: Mapped[str] = mapped_column(String(255))
    confirmed_fault: Mapped[str | None] = mapped_column(String(255))
    verification_status: Mapped[str] = mapped_column(String(255))
    verified_by: Mapped[UUID] = mapped_column(Uuid, ForeignKey("users.user_id"))
    observations: Mapped[str | None] = mapped_column(Text)
    verification_method: Mapped[str | None] = mapped_column(String(255))
    attachments: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
