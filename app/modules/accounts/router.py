"""Account API router."""

import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.accounts import schemas, service
from app.shared.tenant.dependencies import get_tenant_id

router = APIRouter(prefix="/accounts", tags=["Accounts"])


@router.post("/", response_model=schemas.AccountRead, status_code=201)
async def open_account(
    body: schemas.AccountOpen,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.AccountRead:
    account = await service.open_account(
        db,
        tenant_id,
        body.customer_id,
        body.initial_deposit,
        body.currency,
        body.product_id,
    )
    return schemas.AccountRead.model_validate(account)


@router.get("/{account_id}", response_model=schemas.AccountRead)
async def get_account(
    account_id: uuid.UUID,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.AccountRead:
    account = await service.get_account(db, tenant_id, account_id)
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return schemas.AccountRead.model_validate(account)


@router.patch("/{account_id}/status", response_model=schemas.AccountRead)
async def update_status(
    account_id: uuid.UUID,
    body: schemas.AccountStatusUpdate,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.AccountRead:
    account = await service.update_account_status(
        db, tenant_id, account_id, body.status
    )
    if account is None:
        raise HTTPException(status_code=404, detail="Account not found")
    return schemas.AccountRead.model_validate(account)
