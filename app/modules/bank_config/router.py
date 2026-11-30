
"""API routes for bank onboarding and configuration."""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.bank_config import service
from app.modules.bank_config.schemas import (
    AccountProductCreate,
    AccountProductResponse,
    AccountProductUpdate,
    BankConfigurationResponse,
    BankConfigurationUpdate,
    BankOnboardingCreate,
    BankResponse,
)

router = APIRouter(prefix="/banks", tags=["Bank Administration"])


@router.post(
    "",
    response_model=BankResponse,
    status_code=status.HTTP_201_CREATED,
)
async def onboard_bank(
    data: BankOnboardingCreate,
    db: AsyncSession = Depends(get_db),
):
    return await service.onboard_bank(db, data)


@router.get("/{tenant_id}", response_model=BankResponse)
async def get_bank(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    return await service.get_bank(db, tenant_id)


@router.get(
    "/{tenant_id}/configuration",
    response_model=BankConfigurationResponse,
)
async def get_bank_configuration(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    return await service.get_bank_configuration(db, tenant_id)


@router.put(
    "/{tenant_id}/configuration",
    response_model=BankConfigurationResponse,
)
async def update_bank_configuration(
    tenant_id: UUID,
    data: BankConfigurationUpdate,
    db: AsyncSession = Depends(get_db),
):
    return await service.update_bank_configuration(db, tenant_id, data)


@router.post(
    "/{tenant_id}/products",
    response_model=AccountProductResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_account_product(
    tenant_id: UUID,
    data: AccountProductCreate,
    db: AsyncSession = Depends(get_db),
):
    return await service.create_account_product(db, tenant_id, data)


@router.get(
    "/{tenant_id}/products",
    response_model=list[AccountProductResponse],
)
async def list_account_products(
    tenant_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    return await service.list_account_products(db, tenant_id)


@router.patch(
    "/{tenant_id}/products/{product_id}",
    response_model=AccountProductResponse,
)
async def update_account_product(
    tenant_id: UUID,
    product_id: UUID,
    data: AccountProductUpdate,
    db: AsyncSession = Depends(get_db),
):
    return await service.update_account_product(
        db, tenant_id, product_id, data
    )
