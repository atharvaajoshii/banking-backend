"""Customer Pydantic schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, EmailStr, Field

from app.modules.customers.models import KYCStatus


class CustomerCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: str = Field(..., min_length=5, max_length=20)


class CustomerRead(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    full_name: str
    email: str
    phone: str
    kyc_status: KYCStatus
    created_at: datetime

    model_config = {"from_attributes": True}


class KYCUpdate(BaseModel):
    kyc_status: KYCStatus
