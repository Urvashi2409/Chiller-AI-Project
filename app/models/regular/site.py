from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, Float, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core import constants
from app.core.database import AuditColumns, Base


class Site(AuditColumns, Base):
    __tablename__ = "sites"
    __table_args__ = (
        CheckConstraint("latitude BETWEEN -90 AND 90 AND longitude BETWEEN -180 AND 180", name="site_coordinates"),
        CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name="site_status"),
    )

    site_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255))
    address: Mapped[str] = mapped_column(Text)
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    timezone: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(255), server_default=constants.ACTIVE)
