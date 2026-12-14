from datetime import date, datetime
from uuid import UUID

from pydantic import Field, JsonValue

from app.core import constants
from app.schemas.common import Input, Output, ShortText, Status


class ChillerUpdate(Input):
    site_id: UUID | None = None
    name: ShortText | None = None
    serial_number: ShortText | None = None
    manufacturer: ShortText | None = None
    model: ShortText | None = None
    chiller_type: ShortText | None = None
    rated_capacity_tr: float | None = Field(None, gt=0)
    rated_cop: float | None = Field(None, gt=0)
    rated_power_kw: float | None = Field(None, gt=0)
    refrigerant_type: ShortText | None = None
    compressor_count: int | None = Field(None, gt=0, le=2147483647)
    controller_model: ShortText | None = None
    firmware_version: ShortText | None = None
    operating_limits: dict[str, JsonValue] | None = None
    expected_interval_seconds: int | None = Field(None, gt=0, le=2147483647)
    installation_date: date | None = None
    status: Status | None = None
    reason: ShortText | None = None


class ChillerCreate(ChillerUpdate):
    site_id: UUID
    name: ShortText
    serial_number: ShortText
    manufacturer: ShortText
    model: ShortText
    operating_limits: dict[str, JsonValue] = Field(default_factory=dict)
    expected_interval_seconds: int = Field(constants.DEFAULT_READING_INTERVAL_SECONDS, gt=0, le=2147483647)
    status: Status = constants.ACTIVE
    reason: None = Field(None, exclude=True)


class ChillerResponse(ChillerCreate, Output):
    chiller_id: UUID
    configuration_version: int
    created_at: datetime
    updated_at: datetime
