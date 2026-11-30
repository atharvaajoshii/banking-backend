"""Approval Pydantic schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.modules.approvals.models import ApprovalStatus


class ApprovalAction(BaseModel):
    remarks: str | None = Field(default=None, max_length=500)


class ApprovalRead(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    transaction_id: uuid.UUID
    maker_id: uuid.UUID
    checker_id: uuid.UUID | None
    status: ApprovalStatus
    remarks: str | None
    created_at: datetime
    resolved_at: datetime | None

    model_config = {"from_attributes": True}
