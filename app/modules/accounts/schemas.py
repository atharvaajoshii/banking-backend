"""Account Pydantic schemas."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.modules.accounts.models import AccountStatus


class AccountOpen(BaseModel):
    customer_id: uuid.UUID
    product_id: uuid.UUID | None = None
    initial_deposit: Decimal = Field(..., gt=0, decimal_places=4)
    currency: str = Field(default="INR", max_length=3)


class AccountRead(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    customer_id: uuid.UUID
    product_id: uuid.UUID | None
    account_number: str
    currency: str
    balance: Decimal
    status: AccountStatus
    version: int
    created_at: datetime

    model_config = {"from_attributes": True}


class AccountStatusUpdate(BaseModel):
    status: AccountStatus
