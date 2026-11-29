"""Tenant context dependencies – extracts tenant & employee IDs from headers."""

from uuid import UUID

from fastapi import Header

from app.core.config import settings


async def get_tenant_id(
    x_tenant_id: str | None = Header(default=None, alias="X-Tenant-ID"),
) -> UUID:
    """Return the tenant UUID from the request header, falling back to dev default."""
    if x_tenant_id:
        return UUID(x_tenant_id)
    return settings.dev_bank_a_tenant_id


async def get_employee_id(
    x_employee_id: str | None = Header(default=None, alias="X-Employee-ID"),
) -> UUID:
    """Return the employee UUID from the request header."""
    if x_employee_id:
        return UUID(x_employee_id)
    # Default dev employee for convenience
    return UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
