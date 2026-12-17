import uuid

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ApprovalDecisionRequest(BaseModel):
    reason: str | None = Field(
        default=None,
        max_length=2000,
    )


class ApprovalRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    incident_id: uuid.UUID
    tool_call_id: str
    tool_name: str
    arguments: dict
    status: Literal["pending", "approved", "rejected", "expired"]
    decision_reason: str | None
    expires_at: datetime
    created_at: datetime
    decided_at: datetime | None
