from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import EmailStr, Field, SecretStr

from app.core import constants
from app.schemas.common import Input, Output, Role, ShortText, Status

Password = Annotated[SecretStr, Field(min_length=12, max_length=1024)]


class UserCreate(Input):
    name: ShortText
    email: EmailStr
    password: Password
    role: Role
    status: Status = constants.ACTIVE


class UserUpdate(Input):
    name: ShortText | None = None
    email: EmailStr | None = None
    password: Password | None = None
    role: Role | None = None
    status: Status | None = None


class UserResponse(Output):
    user_id: UUID
    name: str
    email: EmailStr
    role: Role
    status: Status
    created_at: datetime
    updated_at: datetime
