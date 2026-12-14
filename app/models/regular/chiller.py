from datetime import date
from uuid import UUID, uuid4
from pydantic import JsonValue

from sqlalchemy import CheckConstraint, Date, Float, ForeignKey, Integer, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core import constants
from app.core.database import AuditColumns, Base


class Chiller(AuditColumns, Base):
    __tablename__ = "chillers"
    __table_args__ = (
        CheckConstraint("expected_interval_seconds > 0 AND configuration_version > 0", name="chiller_intervals"),
        CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name="chiller_status"),
    )

    chiller_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    site_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("sites.site_id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    serial_number: Mapped[str] = mapped_column(String(255), unique=True)
    manufacturer: Mapped[str] = mapped_column(String(255))
    model: Mapped[str] = mapped_column(String(255))
    chiller_type: Mapped[str | None] = mapped_column(String(255))
    rated_capacity_tr: Mapped[float | None] = mapped_column(Float)
    rated_cop: Mapped[float | None] = mapped_column(Float)
    rated_power_kw: Mapped[float | None] = mapped_column(Float)
    refrigerant_type: Mapped[str | None] = mapped_column(String(255))
    compressor_count: Mapped[int | None] = mapped_column(Integer)
    controller_model: Mapped[str | None] = mapped_column(String(255))
    firmware_version: Mapped[str | None] = mapped_column(String(255))
    operating_limits: Mapped[JsonValue] = mapped_column(JSONB(none_as_null=True), nullable=False, server_default="{}")
    expected_interval_seconds: Mapped[int] = mapped_column(Integer, server_default=str(constants.DEFAULT_READING_INTERVAL_SECONDS))
    configuration_version: Mapped[int] = mapped_column(Integer, server_default="1")
    installation_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(255), server_default=constants.ACTIVE)
