from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Query
from pydantic import AfterValidator, AwareDatetime, BaseModel, ConfigDict, StringConstraints

from app.core import constants
from app.core.database import utcnow
from app.core.config import settings

Status = constants.AssetStatus
Role = constants.UserRole
ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]
Limit = Annotated[int, Query(ge=1, le=constants.MAX_PAGE_SIZE)]
Offset = Annotated[int, Query(ge=0)]


def validate_event_time(value: datetime) -> datetime:
    if value > utcnow() + timedelta(seconds=settings.future_skew_seconds):
        raise ValueError("Timestamp exceeds the permitted future clock skew")
    return value.astimezone(UTC)


EventTime = Annotated[AwareDatetime, AfterValidator(validate_event_time)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Output(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ErrorDetails(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetails


class Success(BaseModel):
    status: Literal["success"] = "success"


class EventResponse(Success):
    event_id: UUID
    timestamp: datetime
    duplicate: bool
