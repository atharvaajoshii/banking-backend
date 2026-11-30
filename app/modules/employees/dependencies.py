"""Employee authentication dependencies."""

from uuid import UUID

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.employees.models import Employee
from app.modules.employees.security import decode_access_token

bearer_scheme = HTTPBearer()


async def get_current_employee(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Employee:
    try:
        payload = decode_access_token(credentials.credentials)
        employee_id = UUID(payload["sub"])
        tenant_id = UUID(payload["tenant_id"])
    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
        ) from None

    employee = await db.get(Employee, employee_id)

    if (
        not employee
        or not employee.is_active
        or employee.tenant_id != tenant_id
    ):
        raise HTTPException(status_code=401, detail="Employee not authenticated")

    return employee