
"""Business logic for bank configuration."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.bank_config.models import (
    AccountProduct,
    BankConfiguration,
    Tenant,
)
from app.modules.bank_config.schemas import (
    AccountProductCreate,
    AccountProductUpdate,
    BankConfigurationUpdate,
    BankOnboardingCreate,
)
from app.modules.employees.rbac import seed_default_roles


async def onboard_bank(
    db: AsyncSession,
    data: BankOnboardingCreate,
) -> Tenant:
    existing = await db.scalar(
        select(Tenant).where(Tenant.bank_code == data.bank_code.upper())
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bank code already exists",
        )

    tenant = Tenant(
        bank_name=data.bank_name,
        bank_code=data.bank_code.upper(),
    )

    tenant.configuration = BankConfiguration(
        **data.configuration.model_dump()
    )

    db.add(tenant)
    await db.flush()

    # Seed default roles and permissions for the new bank.
    await seed_default_roles(db, tenant.id)

    await db.refresh(tenant)
    return tenant

async def get_bank(db: AsyncSession, tenant_id: UUID) -> Tenant:
    tenant = await db.scalar(
        select(Tenant).where(Tenant.id == tenant_id)
    )
    if not tenant:
        raise HTTPException(status_code=404, detail="Bank not found")
    return tenant


async def get_bank_configuration(
    db: AsyncSession,
    tenant_id: UUID,
) -> BankConfiguration:
    configuration = await db.scalar(
        select(BankConfiguration).where(
            BankConfiguration.tenant_id == tenant_id
        )
    )
    if not configuration:
        raise HTTPException(
            status_code=404,
            detail="Bank configuration not found",
        )
    return configuration


async def update_bank_configuration(
    db: AsyncSession,
    tenant_id: UUID,
    data: BankConfigurationUpdate,
) -> BankConfiguration:
    configuration = await get_bank_configuration(db, tenant_id)

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(configuration, field, value)

    await db.flush()
    await db.refresh(configuration)
    return configuration


async def create_account_product(
    db: AsyncSession,
    tenant_id: UUID,
    data: AccountProductCreate,
) -> AccountProduct:
    await get_bank(db, tenant_id)

    existing = await db.scalar(
        select(AccountProduct).where(
            AccountProduct.tenant_id == tenant_id,
            AccountProduct.product_code == data.product_code,
        )
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail="Product code already exists for this bank",
        )

    product = AccountProduct(
        tenant_id=tenant_id,
        **data.model_dump(),
    )
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


async def list_account_products(
    db: AsyncSession,
    tenant_id: UUID,
) -> list[AccountProduct]:
    result = await db.scalars(
        select(AccountProduct).where(
            AccountProduct.tenant_id == tenant_id
        )
    )
    return list(result.all())


async def update_account_product(
    db: AsyncSession,
    tenant_id: UUID,
    product_id: UUID,
    data: AccountProductUpdate,
) -> AccountProduct:
    product = await db.scalar(
        select(AccountProduct).where(
            AccountProduct.id == product_id,
            AccountProduct.tenant_id == tenant_id,
        )
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(product, field, value)

    await db.flush()
    await db.refresh(product)
    return product
