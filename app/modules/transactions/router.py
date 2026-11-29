"""Transaction API router."""

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.transactions import schemas, service
from app.shared.tenant.dependencies import get_employee_id, get_tenant_id

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("/deposit", response_model=schemas.TransactionRead, status_code=201)
async def deposit(
    body: schemas.DepositRequest,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    employee_id: uuid.UUID = Depends(get_employee_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.TransactionRead:
    tx = await service.deposit(
        db,
        tenant_id,
        body.account_id,
        body.amount,
        body.currency,
        body.idempotency_key,
        employee_id,
    )
    return schemas.TransactionRead.model_validate(tx)


@router.post("/withdrawal", response_model=schemas.TransactionRead, status_code=201)
async def withdrawal(
    body: schemas.WithdrawalRequest,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    employee_id: uuid.UUID = Depends(get_employee_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.TransactionRead:
    tx = await service.withdraw(
        db,
        tenant_id,
        body.account_id,
        body.amount,
        body.currency,
        body.idempotency_key,
        employee_id,
    )
    return schemas.TransactionRead.model_validate(tx)


@router.post("/transfer", response_model=schemas.TransactionRead, status_code=201)
async def transfer(
    body: schemas.TransferRequest,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    employee_id: uuid.UUID = Depends(get_employee_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.TransactionRead:
    tx = await service.transfer(
        db,
        tenant_id,
        body.source_account_id,
        body.dest_account_id,
        body.amount,
        body.currency,
        body.idempotency_key,
        employee_id,
    )
    return schemas.TransactionRead.model_validate(tx)


@router.get(
    "/history/{account_id}", response_model=list[schemas.LedgerEntryRead]
)
async def transaction_history(
    account_id: uuid.UUID,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> list[schemas.LedgerEntryRead]:
    entries = await service.get_history(db, tenant_id, account_id, skip, limit)
    return [schemas.LedgerEntryRead.model_validate(e) for e in entries]
