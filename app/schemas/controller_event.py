from typing import Literal
from uuid import UUID

from pydantic import JsonValue

from app.schemas.common import EventTime, Input, ShortText


class ControllerEventRequest(Input):
    timestamp: EventTime
    chiller_id: UUID
    source_event_id: ShortText
    event_type: Literal["ALARM", "COMMAND", "EXECUTION", "STATE_CHANGE"]
    event_code: ShortText | None = None
    component: ShortText | None = None
    alarm_code: ShortText | None = None
    severity: ShortText | None = None
    triggered_by: ShortText | None = None
    old_value: JsonValue = None
    new_value: JsonValue = None
    reason: ShortText | None = None
    execution_status: ShortText | None = None
    correlation_id: ShortText | None = None
    source: ShortText
    metadata: dict[str, JsonValue] | None = None
