from typing import Literal
from uuid import UUID

from pydantic import Field, JsonValue

from app.schemas.common import EventTime, Input, ShortText


class HumanActionRequest(Input):
    event_id: UUID
    timestamp: EventTime
    action_id: UUID
    performed_by: UUID | None = None
    action_type: Literal["MAINTENANCE", "INSPECTION", "CLEANING", "REPAIR", "MANUAL_INTERVENTION"]
    component: ShortText | None = None
    status: ShortText
    reason: ShortText | None = None
    observations: str | None = Field(None, max_length=4000)
    old_value: JsonValue = None
    new_value: JsonValue = None
    attachments: list[JsonValue] | None = None
    source: ShortText = "PORTAL"
    metadata: dict[str, JsonValue] | None = None
