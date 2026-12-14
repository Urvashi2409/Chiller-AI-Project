from datetime import datetime
from uuid import UUID
from pydantic import JsonValue

from sqlalchemy import desc, Boolean, DateTime, Float, ForeignKey, Index, String, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ChillerReading(Base):
    __tablename__ = "chiller_readings"
    __table_args__ = (
        Index("ix_chiller_readings_time", desc("timestamp")),
        Index("ix_readings_site_time", "site_id", "timestamp"),
    )

    chiller_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("chillers.chiller_id"), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    site_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("sites.site_id"))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    physics_version: Mapped[str | None] = mapped_column(String(255))
    tei: Mapped[float | None] = mapped_column(Float)
    teo: Mapped[float | None] = mapped_column(Float)
    tci: Mapped[float | None] = mapped_column(Float)
    tco: Mapped[float | None] = mapped_column(Float)
    pre: Mapped[float | None] = mapped_column(Float)
    prc: Mapped[float | None] = mapped_column(Float)
    fwe: Mapped[float | None] = mapped_column(Float)
    fwc: Mapped[float | None] = mapped_column(Float)
    discharge_temperature: Mapped[float | None] = mapped_column(Float)
    suction_temperature: Mapped[float | None] = mapped_column(Float)
    oil_temperature: Mapped[float | None] = mapped_column(Float)
    oil_pressure: Mapped[float | None] = mapped_column(Float)
    power_kw: Mapped[float | None] = mapped_column(Float)
    voltage: Mapped[float | None] = mapped_column(Float)
    current: Mapped[float | None] = mapped_column(Float)
    cop: Mapped[float | None] = mapped_column(Float)
    delta_te: Mapped[float | None] = mapped_column(Float)
    delta_tc: Mapped[float | None] = mapped_column(Float)
    cooling_load_kw: Mapped[float | None] = mapped_column(Float)
    capacity_tr: Mapped[float | None] = mapped_column(Float)
    kw_per_tr: Mapped[float | None] = mapped_column(Float)
    energy_kwh: Mapped[float | None] = mapped_column(Float)
    cumulative_energy_kwh: Mapped[float | None] = mapped_column(Float)
    load_percentage: Mapped[float | None] = mapped_column(Float)
    runtime_hours: Mapped[float | None] = mapped_column(Float)
    compressor_speed: Mapped[float | None] = mapped_column(Float)
    fan_speed: Mapped[float | None] = mapped_column(Float)
    temperature_setpoint: Mapped[float | None] = mapped_column(Float)
    operating_status: Mapped[str | None] = mapped_column(String(255))
    operating_mode: Mapped[str | None] = mapped_column(String(255))
    compressor_status: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    manual_override: Mapped[bool | None] = mapped_column(Boolean)
    active_alarm_codes: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
    quality_status: Mapped[str] = mapped_column(String(255))
    quality_flags: Mapped[JsonValue] = mapped_column(JSONB(none_as_null=True), nullable=False)
    extra_metrics: Mapped[JsonValue | None] = mapped_column(JSONB(none_as_null=True))
