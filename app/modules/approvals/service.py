"""Approval service – maker-checker workflow with atomic ledger execution."""

import uuid
from datetime import UTC, datetime

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.accounts.models import Account
from app.modules.approvals.models import ApprovalRequest, ApprovalStatus
from app.modules.ledger.models import EntryType, LedgerEntry
from app.modules.transactions.models import (
    Transaction,
    TransactionStatus,
    TransactionType,
)


async def create_approval_request(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    transaction_id: uuid.UUID,
    maker_id: uuid.UUID,
) -> ApprovalRequest:
    """Create a pending approval request for a high-value transaction."""
    approval = ApprovalRequest(
        tenant_id=tenant_id,
        transaction_id=transaction_id,
        maker_id=maker_id,
    )
    db.add(approval)
    await db.flush()
    return approval


async def get_pending_approvals(
    db: AsyncSession, tenant_id: uuid.UUID
) -> list[ApprovalRequest]:
    stmt = (
        select(ApprovalRequest)
        .where(
            ApprovalRequest.tenant_id == tenant_id,
            ApprovalRequest.status == ApprovalStatus.PENDING,
        )
        .order_by(ApprovalRequest.created_at.desc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def _get_approval(
    db: AsyncSession, tenant_id: uuid.UUID, approval_id: uuid.UUID
) -> ApprovalRequest:
    stmt = select(ApprovalRequest).where(
        ApprovalRequest.tenant_id == tenant_id,
        ApprovalRequest.id == approval_id,
    )
    result = await db.execute(stmt)
    approval = result.scalar_one_or_none()
    if approval is None:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if approval.status != ApprovalStatus.PENDING:
        raise HTTPException(
            status_code=400,
            detail=f"Approval already {approval.status.value}",
        )
    return approval


async def _execute_transaction(
    db: AsyncSession, tx: Transaction, tenant_id: uuid.UUID
) -> None:
    """Execute the actual balance updates and ledger entries for an approved tx."""
    if tx.tx_type == TransactionType.DEPOSIT:
        acct_stmt = (
            select(Account)
            .where(Account.id == tx.dest_account_id, Account.tenant_id == tenant_id)
            .with_for_update()
        )
        result = await db.execute(acct_stmt)
        account = result.scalar_one()
        account.balance += tx.amount
        account.version += 1
        db.add(
            LedgerEntry(
                tenant_id=tenant_id,
                transaction_id=tx.id,
                account_id=account.id,
                entry_type=EntryType.CREDIT,
                amount=tx.amount,
                balance_after=account.balance,
            )
        )

    elif tx.tx_type == TransactionType.WITHDRAWAL:
        acct_stmt = (
            select(Account)
            .where(
                Account.id == tx.source_account_id, Account.tenant_id == tenant_id
            )
            .with_for_update()
        )
        result = await db.execute(acct_stmt)
        account = result.scalar_one()
        if account.balance < tx.amount:
            raise HTTPException(
                status_code=400,
                detail="Insufficient balance at time of approval",
            )
        account.balance -= tx.amount
        account.version += 1
        db.add(
            LedgerEntry(
                tenant_id=tenant_id,
                transaction_id=tx.id,
                account_id=account.id,
                entry_type=EntryType.DEBIT,
                amount=tx.amount,
                balance_after=account.balance,
            )
        )

    elif tx.tx_type == TransactionType.TRANSFER:
        # Lock both in consistent order
        ids = sorted([tx.source_account_id, tx.dest_account_id])
        stmt_a = (
            select(Account)
            .where(Account.id == ids[0], Account.tenant_id == tenant_id)
            .with_for_update()
        )
        stmt_b = (
            select(Account)
            .where(Account.id == ids[1], Account.tenant_id == tenant_id)
            .with_for_update()
        )
        res_a = await db.execute(stmt_a)
        res_b = await db.execute(stmt_b)
        acct_a = res_a.scalar_one()
        acct_b = res_b.scalar_one()

        source = acct_a if acct_a.id == tx.source_account_id else acct_b
        dest = acct_b if acct_b.id == tx.dest_account_id else acct_a

        if source.balance < tx.amount:
            raise HTTPException(
                status_code=400,
                detail="Insufficient balance at time of approval",
            )

        source.balance -= tx.amount
        source.version += 1
        dest.balance += tx.amount
        dest.version += 1

        db.add(
            LedgerEntry(
                tenant_id=tenant_id,
                transaction_id=tx.id,
                account_id=source.id,
                entry_type=EntryType.DEBIT,
                amount=tx.amount,
                balance_after=source.balance,
            )
        )
        db.add(
            LedgerEntry(
                tenant_id=tenant_id,
                transaction_id=tx.id,
                account_id=dest.id,
                entry_type=EntryType.CREDIT,
                amount=tx.amount,
                balance_after=dest.balance,
            )
        )

    await db.flush()


async def approve(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    approval_id: uuid.UUID,
    checker_id: uuid.UUID,
    remarks: str | None = None,
) -> ApprovalRequest:
    approval = await _get_approval(db, tenant_id, approval_id)

    if approval.maker_id == checker_id:
        raise HTTPException(
            status_code=403,
            detail="Maker and checker cannot be the same person",
        )

    # Load the transaction
    tx_stmt = select(Transaction).where(Transaction.id == approval.transaction_id)
    tx_result = await db.execute(tx_stmt)
    tx = tx_result.scalar_one()

    # Execute the ledger updates atomically
    await _execute_transaction(db, tx, tenant_id)

    # Mark transaction and approval as completed
    tx.status = TransactionStatus.COMPLETED
    approval.status = ApprovalStatus.APPROVED
    approval.checker_id = checker_id
    approval.remarks = remarks
    approval.resolved_at = datetime.now(UTC)

    await db.flush()
    await db.refresh(approval)
    return approval


async def reject(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    approval_id: uuid.UUID,
    checker_id: uuid.UUID,
    remarks: str | None = None,
) -> ApprovalRequest:
    approval = await _get_approval(db, tenant_id, approval_id)

    if approval.maker_id == checker_id:
        raise HTTPException(
            status_code=403,
            detail="Maker and checker cannot be the same person",
        )

    # Load and reject the transaction
    tx_stmt = select(Transaction).where(Transaction.id == approval.transaction_id)
    tx_result = await db.execute(tx_stmt)
    tx = tx_result.scalar_one()
    tx.status = TransactionStatus.REJECTED

    approval.status = ApprovalStatus.REJECTED
    approval.checker_id = checker_id
    approval.remarks = remarks
    approval.resolved_at = datetime.now(UTC)

    await db.flush()
    await db.refresh(approval)
    return approval
