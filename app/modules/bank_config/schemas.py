
"""Pydantic schemas for bank configuration APIs."""
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BankConfigurationInput(BaseModel):
    default_currency: str = Field(default="INR", min_length=3, max_length=3)
    country_code: str = Field(default="IN", min_length=2, max_length=2)
    timezone: str = "Asia/Kolkata"
    supported_features: dict[str, bool] = Field(default_factory=dict)
    default_per_transaction_limit: Decimal | None = Field(default=None, gt=0)
    default_daily_transaction_limit: Decimal | None = Field(default=None, gt=0)


class BankOnboardingCreate(BaseModel):
    bank_name: str = Field(min_length=2, max_length=255)
    bank_code: str = Field(min_length=2, max_length=30)
    configuration: BankConfigurationInput = Field(
        default_factory=BankConfigurationInput
    )


class BankConfigurationUpdate(BaseModel):
    default_currency: str | None = Field(default=None, min_length=3, max_length=3)
    country_code: str | None = Field(default=None, min_length=2, max_length=2)
    timezone: str | None = None
    supported_features: dict[str, bool] | None = None
    default_per_transaction_limit: Decimal | None = Field(default=None, gt=0)
    default_daily_transaction_limit: Decimal | None = Field(default=None, gt=0)


class BankResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    bank_name: str
    bank_code: str
    is_active: bool


class BankConfigurationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    default_currency: str
    country_code: str
    timezone: str
    supported_features: dict[str, bool]
    default_per_transaction_limit: Decimal | None
    default_daily_transaction_limit: Decimal | None


class AccountProductCreate(BaseModel):
    product_name: str = Field(min_length=2, max_length=100)
    product_code: str = Field(min_length=2, max_length=30)
    account_type: Literal["SAVINGS", "CURRENT"]
    currency: str = Field(default="INR", min_length=3, max_length=3)
    minimum_balance: Decimal = Field(default=Decimal("0.0000"), ge=0)
    per_transaction_limit: Decimal | None = Field(default=None, gt=0)
    daily_transaction_limit: Decimal | None = Field(default=None, gt=0)


class AccountProductUpdate(BaseModel):
    product_name: str | None = Field(default=None, min_length=2, max_length=100)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    minimum_balance: Decimal | None = Field(default=None, ge=0)
    per_transaction_limit: Decimal | None = Field(default=None, gt=0)
    daily_transaction_limit: Decimal | None = Field(default=None, gt=0)
    is_active: bool | None = None

class AccountProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    tenant_id: UUID
    product_name: str
    product_code: str
    account_type: str
    currency: str
    minimum_balance: Decimal
    per_transaction_limit: Decimal | None
    daily_transaction_limit: Decimal | None
    is_active: bool
