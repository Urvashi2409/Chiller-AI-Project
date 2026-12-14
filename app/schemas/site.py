from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import Field, field_validator

from app.core import constants
from app.schemas.common import Input, Output, ShortText, Status


class SiteUpdate(Input):
    name: ShortText | None = None
    address: ShortText | None = None
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    timezone: ShortText | None = None
    status: Status | None = None

    @field_validator("timezone")
    @classmethod
    def check_timezone(cls, value):
        if value is not None:
            try:
                ZoneInfo(value)
            except (ZoneInfoNotFoundError, ValueError) as exc:
                raise ValueError("Use an IANA time zone") from exc
        return value


class SiteCreate(SiteUpdate):
    name: ShortText
    address: ShortText
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    timezone: ShortText
    status: Status = constants.ACTIVE


class SiteResponse(SiteCreate, Output):
    site_id: UUID
    created_at: datetime
    updated_at: datetime
