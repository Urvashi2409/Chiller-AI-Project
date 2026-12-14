from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core import constants
from app.core.database import AuditColumns, Base


class User(AuditColumns, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('ADMIN', 'TECHNICIAN', 'VIEWER')", name="user_role"),
        CheckConstraint("status IN ('ACTIVE', 'INACTIVE')", name="user_status"),
    )

    user_id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(255))
    email: Mapped[str] = mapped_column(String(255), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    role: Mapped[str] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(255), server_default=constants.ACTIVE)
