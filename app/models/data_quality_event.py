from datetime import datetime
from uuid import UUID, uuid4
from pydantic import JsonValue

from sqlalchemy import desc, CheckConstraint, DateTime, ForeignKey, Index, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DataQualityEvent(Base):
    __tablename__ = "data_quality_events"
    __table_args__ = (
        Index("ix_data_quality_events_time", desc("timestamp")),
        CheckConstraint("status IN ('OPEN', 'RESOLVED')", name="quality_issue_status"),
        Index("ix_quality_site_time", "site_id", "timestamp"),
        Index("ix_quality_issue_time", "issue_id", "timestamp"),
        Index("ix_data_quality_events_chiller_time", "chiller_id", "timestamp"),
    )

    event_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    issue_id: Mapped[UUID] = mapped_column(Uuid)
    chiller_id: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("chillers.chiller_id"))
    site_id: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("sites.site_id"))
    source: Mapped[str] = mapped_column(String(255))
    issue_type: Mapped[str] = mapped_column(String(255))
    affected_field: Mapped[str | None] = mapped_column(String(255))
    reading_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    expected_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    corrected_value: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    severity: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(255))
    resolved_by: Mapped[UUID | None] = mapped_column(Uuid, ForeignKey("users.user_id"))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
