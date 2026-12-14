from uuid import UUID, uuid4
from pydantic import JsonValue

from sqlalchemy import Integer, String, Text, UniqueConstraint, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import AuditColumns, Base


class ManufacturerAlarmCode(AuditColumns, Base):
    __tablename__ = "manufacturer_alarm_codes"
    __table_args__ = (
        UniqueConstraint("manufacturer", "model", "controller_version", "alarm_code"),
    )

    alarm_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    manufacturer: Mapped[str] = mapped_column(String(255))
    model: Mapped[str] = mapped_column(String(255))
    controller_version: Mapped[str] = mapped_column(String(255))
    alarm_code: Mapped[str] = mapped_column(String(255))
    alarm_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text)
    trigger_condition: Mapped[str | None] = mapped_column(Text)
    controller_response: Mapped[str | None] = mapped_column(Text)
    severity: Mapped[str | None] = mapped_column(String(255))
    possible_causes: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    reset_condition: Mapped[str | None] = mapped_column(Text)
    manual_reference: Mapped[str | None] = mapped_column(String(255))
    manual_page: Mapped[int | None] = mapped_column(Integer)
