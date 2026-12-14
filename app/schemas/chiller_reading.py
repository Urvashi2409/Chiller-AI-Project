from datetime import datetime
from uuid import UUID

from pydantic import Field, JsonValue, StrictBool, StrictFloat

from app.core import constants
from app.schemas.common import EventTime, Input, ShortText, Success


class ChillerReadingRequest(Input):
    chiller_id: UUID
    timestamp: EventTime
    physics_version: ShortText | None = None
    tei: StrictFloat | None = None
    teo: StrictFloat | None = None
    tci: StrictFloat | None = None
    tco: StrictFloat | None = None
    pre: StrictFloat | None = None
    prc: StrictFloat | None = None
    fwe: StrictFloat | None = None
    fwc: StrictFloat | None = None
    discharge_temperature: StrictFloat | None = None
    suction_temperature: StrictFloat | None = None
    oil_temperature: StrictFloat | None = None
    oil_pressure: StrictFloat | None = None
    power_kw: StrictFloat | None = None
    voltage: StrictFloat | None = None
    current: StrictFloat | None = None
    cop: StrictFloat | None = None
    delta_te: StrictFloat | None = None
    delta_tc: StrictFloat | None = None
    cooling_load_kw: StrictFloat | None = None
    capacity_tr: StrictFloat | None = None
    kw_per_tr: StrictFloat | None = None
    energy_kwh: StrictFloat | None = None
    cumulative_energy_kwh: StrictFloat | None = None
    load_percentage: StrictFloat | None = None
    runtime_hours: StrictFloat | None = None
    operating_status: ShortText | None = None
    operating_mode: ShortText | None = None
    compressor_status: JsonValue = None
    compressor_speed: StrictFloat | None = None
    fan_speed: StrictFloat | None = None
    temperature_setpoint: StrictFloat | None = None
    manual_override: StrictBool | None = None
    active_alarm_codes: list[ShortText] | None = None
    extra_metrics: dict[str, JsonValue] | None = None


class BatchRequest(Input):
    readings: list[ChillerReadingRequest] = Field(min_length=1, max_length=constants.MAX_BATCH_SIZE)


class ChillerReadingResponse(Success):
    chiller_id: UUID
    timestamp: datetime
    quality_status: constants.ReadingQuality
    duplicate: bool


class BatchResponse(Success):
    readings: list[ChillerReadingResponse]
