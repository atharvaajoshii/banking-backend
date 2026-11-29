"""Customer API router."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.customers import schemas, service
from app.shared.tenant.dependencies import get_tenant_id

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.post("/", response_model=schemas.CustomerRead, status_code=201)
async def create_customer(
    body: schemas.CustomerCreate,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.CustomerRead:
    customer = await service.create_customer(
        db, tenant_id, body.full_name, body.email, body.phone
    )
    return schemas.CustomerRead.model_validate(customer)


@router.get("/{customer_id}", response_model=schemas.CustomerRead)
async def get_customer(
    customer_id: uuid.UUID,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.CustomerRead:
    customer = await service.get_customer(db, tenant_id, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return schemas.CustomerRead.model_validate(customer)


@router.get("/", response_model=list[schemas.CustomerRead])
async def search_customers(
    q: str | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> list[schemas.CustomerRead]:
    customers = await service.search_customers(db, tenant_id, q, skip, limit)
    return [schemas.CustomerRead.model_validate(c) for c in customers]


@router.patch("/{customer_id}/kyc", response_model=schemas.CustomerRead)
async def update_kyc(
    customer_id: uuid.UUID,
    body: schemas.KYCUpdate,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.CustomerRead:
    customer = await service.update_kyc_status(
        db, tenant_id, customer_id, body.kyc_status
    )
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return schemas.CustomerRead.model_validate(customer)


@router.get("/{customer_id}/accounts")
async def list_customer_accounts(
    customer_id: uuid.UUID,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> list:
    from app.modules.accounts import schemas as acc_schemas
    from app.modules.accounts.service import get_accounts_by_customer

    accounts = await get_accounts_by_customer(db, tenant_id, customer_id)
    return [acc_schemas.AccountRead.model_validate(a) for a in accounts]
