from uuid import UUID

from pydantic import Field, JsonValue, model_validator

from app.core import constants
from app.schemas.common import EventTime, Input, ShortText


class FaultVerificationRequest(Input):
    event_id: UUID
    timestamp: EventTime
    related_controller_event_id: UUID | None = None
    related_controller_event_timestamp: EventTime | None = None
    suspected_fault: ShortText
    confirmed_fault: ShortText | None = None
    verification_status: constants.FaultVerificationStatus
    observations: str | None = Field(None, max_length=4000)
    verification_method: ShortText | None = None
    attachments: list[JsonValue] | None = None

    @model_validator(mode="after")
    def validate_reference(self):
        if (self.related_controller_event_id is None) != (self.related_controller_event_timestamp is None):
            raise ValueError("Supply both controller event reference fields")
        if self.verification_status == constants.FAULT_VERIFIED and self.confirmed_fault is None:
            raise ValueError("Supply the confirmed fault for a verified fault")
        return self
