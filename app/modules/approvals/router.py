"""Approval API router."""

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.modules.approvals import schemas, service
from app.shared.tenant.dependencies import get_employee_id, get_tenant_id

router = APIRouter(prefix="/approvals", tags=["Approvals"])


@router.get("/pending", response_model=list[schemas.ApprovalRead])
async def list_pending(
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    db: AsyncSession = Depends(get_db),
) -> list[schemas.ApprovalRead]:
    approvals = await service.get_pending_approvals(db, tenant_id)
    return [schemas.ApprovalRead.model_validate(a) for a in approvals]


@router.post("/{approval_id}/approve", response_model=schemas.ApprovalRead)
async def approve_transaction(
    approval_id: uuid.UUID,
    body: schemas.ApprovalAction,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    checker_id: uuid.UUID = Depends(get_employee_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.ApprovalRead:
    approval = await service.approve(
        db, tenant_id, approval_id, checker_id, body.remarks
    )
    return schemas.ApprovalRead.model_validate(approval)


@router.post("/{approval_id}/reject", response_model=schemas.ApprovalRead)
async def reject_transaction(
    approval_id: uuid.UUID,
    body: schemas.ApprovalAction,
    tenant_id: uuid.UUID = Depends(get_tenant_id),
    checker_id: uuid.UUID = Depends(get_employee_id),
    db: AsyncSession = Depends(get_db),
) -> schemas.ApprovalRead:
    approval = await service.reject(
        db, tenant_id, approval_id, checker_id, body.remarks
    )
    return schemas.ApprovalRead.model_validate(approval)
