from datetime import datetime
from uuid import UUID
from pydantic import JsonValue

from sqlalchemy import desc, Index, DateTime, Float, ForeignKey, Integer, String, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class WeatherReading(Base):
    __tablename__ = "weather_readings"
    __table_args__ = (Index("ix_weather_readings_time", desc("timestamp")),)

    site_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("sites.site_id"), primary_key=True)
    source: Mapped[str] = mapped_column(String(255), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    temperature: Mapped[float | None] = mapped_column(Float)
    relative_humidity: Mapped[float | None] = mapped_column(Float)
    wet_bulb_temperature: Mapped[float | None] = mapped_column(Float)
    surface_pressure: Mapped[float | None] = mapped_column(Float)
    wind_speed: Mapped[float | None] = mapped_column(Float)
    wind_direction: Mapped[float | None] = mapped_column(Float)
    wind_gust: Mapped[float | None] = mapped_column(Float)
    dust: Mapped[float | None] = mapped_column(Float)
    pm10: Mapped[float | None] = mapped_column(Float)
    pm2_5: Mapped[float | None] = mapped_column(Float)
    visibility: Mapped[float | None] = mapped_column(Float)
    precipitation: Mapped[float | None] = mapped_column(Float)
    weather_code: Mapped[int | None] = mapped_column(Integer)
    dust_storm_status: Mapped[str | None] = mapped_column(String(255))
    data_type: Mapped[str] = mapped_column(String(255))
    quality_status: Mapped[str] = mapped_column(String(255))
    quality_flags: Mapped[JsonValue] = mapped_column(JSONB(none_as_null=True), nullable=False)
