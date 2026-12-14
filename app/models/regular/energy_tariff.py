from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, Uuid, text
from sqlalchemy.dialects.postgresql import ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import AuditColumns, Base


class EnergyTariff(AuditColumns, Base):
    __tablename__ = "energy_tariffs"
    __table_args__ = (
        CheckConstraint("price_per_kwh >= 0 AND (effective_to IS NULL OR effective_from < effective_to)", name="valid_tariff"),
        ExcludeConstraint(("site_id", "="), (text("tstzrange(effective_from, effective_to, '[)')"), "&&"), name="nonoverlapping_tariffs"),
    )

    tariff_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    site_id: Mapped[UUID] = mapped_column(Uuid, ForeignKey("sites.site_id"))
    price_per_kwh: Mapped[Decimal] = mapped_column(Numeric(14, 6))
    currency: Mapped[str] = mapped_column(String(255))
    effective_from: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    effective_to: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
