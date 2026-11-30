"""Employee authentication routes."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db
from app.modules.employees.dependencies import get_current_employee
from app.modules.employees.models import Employee
from app.modules.employees.schemas import (
    EmployeeLogin,
    EmployeeRegister,
    EmployeeResponse,
    TokenResponse,
)
from app.modules.employees.service import login_employee, register_employee

router = APIRouter(prefix="/employees", tags=["Employees"])


@router.post(
    "/register",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    data: EmployeeRegister,
    db: AsyncSession = Depends(get_db),
):
    return await register_employee(db, data)


@router.post("/login", response_model=TokenResponse)
async def login(
    data: EmployeeLogin,
    db: AsyncSession = Depends(get_db),
):
    token, employee = await login_employee(
        db, data.tenant_id, str(data.email), data.password
    )
    return TokenResponse(
        access_token=token,
        expires_in=settings.access_token_expire_minutes * 60,
        employee=employee,
    )


@router.get("/me", response_model=EmployeeResponse)
async def get_profile(
    employee: Employee = Depends(get_current_employee),
):
    return employee