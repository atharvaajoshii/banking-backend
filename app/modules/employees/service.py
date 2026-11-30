"""Employee registration and authentication services."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.bank_config.models import Tenant
from app.modules.employees.models import Employee
from app.modules.employees.schemas import EmployeeRegister
from app.modules.employees.security import (
    create_access_token,
    hash_password,
    verify_password,
)


async def register_employee(db: AsyncSession, data: EmployeeRegister) -> Employee:
    tenant = await db.get(Tenant, data.tenant_id)

    if not tenant or not tenant.is_active:
        raise HTTPException(status_code=404, detail="Active bank not found")

    result = await db.execute(
        select(Employee).where(
            Employee.tenant_id == data.tenant_id,
            Employee.email == data.email,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Employee already exists")

    employee = Employee(
        tenant_id=data.tenant_id,
        full_name=data.full_name,
        email=str(data.email).lower(),
        password_hash=hash_password(data.password),
        role=data.role,
    )
    db.add(employee)
    await db.flush()
    await db.refresh(employee)
    return employee


async def login_employee(
    db: AsyncSession,
    tenant_id: UUID,
    email: str,
    password: str,
) -> tuple[str, Employee]:
    result = await db.execute(
        select(Employee).where(
            Employee.tenant_id == tenant_id,
            Employee.email == email.lower(),
        )
    )
    employee = result.scalar_one_or_none()

    if (
        not employee
        or not employee.is_active
        or not verify_password(password, employee.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    token = create_access_token(employee.id, employee.tenant_id)
    return token, employee