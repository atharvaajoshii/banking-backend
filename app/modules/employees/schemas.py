"""Employee request and response schemas."""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class EmployeeRegister(BaseModel):
    """Employee registration request."""

    tenant_id: UUID
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    role: str = "TELLER"


class EmployeeLogin(BaseModel):
    """Employee login request."""

    tenant_id: UUID
    email: EmailStr
    password: str


class EmployeeResponse(BaseModel):
    """Public employee details."""

    id: UUID
    tenant_id: UUID
    full_name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    """JWT authentication response."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int
    employee: EmployeeResponse