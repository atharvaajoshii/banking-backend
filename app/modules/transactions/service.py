"""Transaction service – deposit, withdrawal, transfer with double-entry ledger."""

import uuid
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.accounts.models import Account, AccountStatus
from app.modules.ledger.models import EntryType, LedgerEntry
from app.modules.transactions.models import (
    Transaction,
    TransactionStatus,
    TransactionType,
)
from app.shared.interfaces.bank_config_provider import BankConfigProvider


async def _check_idempotency(
    db: AsyncSession, tenant_id: uuid.UUID, idempotency_key: str
) -> Transaction | None:
    """Return existing transaction if this key was already used."""
    stmt = select(Transaction).where(
        Transaction.tenant_id == tenant_id,
        Transaction.idempotency_key == idempotency_key,
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def _lock_account(
    db: AsyncSession, tenant_id: uuid.UUID, account_id: uuid.UUID
) -> Account:
    """SELECT … FOR UPDATE on the account row."""
    stmt = (
        select(Account)
        .where(Account.tenant_id == tenant_id, Account.id == account_id)
        .with_for_update()
    )
    result = await db.execute(stmt)
    account = result.scalar_one_or_none()
    if account is None:
        raise HTTPException(status_code=404, detail=f"Account {account_id} not found")
    if account.status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=400,
            detail=f"Account {account_id} is {account.status.value}",
        )
    return account


def _needs_approval(tenant_id: uuid.UUID, amount: Decimal) -> bool:
    rules = BankConfigProvider.get_rules(tenant_id)
    return amount > rules.approval_threshold


async def deposit(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    account_id: uuid.UUID,
    amount: Decimal,
    currency: str,
    idempotency_key: str,
    initiated_by: uuid.UUID,
) -> Transaction:
    existing = await _check_idempotency(db, tenant_id, idempotency_key)
    if existing:
        return existing

    account = await _lock_account(db, tenant_id, account_id)

    requires_approval = _needs_approval(tenant_id, amount)
    status = (
        TransactionStatus.PENDING_APPROVAL
        if requires_approval
        else TransactionStatus.COMPLETED
    )

    tx = Transaction(
        tenant_id=tenant_id,
        idempotency_key=idempotency_key,
        tx_type=TransactionType.DEPOSIT,
        amount=amount,
        currency=currency,
        source_account_id=None,
        dest_account_id=account_id,
        status=status,
        initiated_by=initiated_by,
    )
    db.add(tx)
    await db.flush()

    if not requires_approval:
        account.balance += amount
        account.version += 1
        entry = LedgerEntry(
            tenant_id=tenant_id,
            transaction_id=tx.id,
            account_id=account_id,
            entry_type=EntryType.CREDIT,
            amount=amount,
            balance_after=account.balance,
        )
        db.add(entry)
        await db.flush()
    else:
        # Create pending approval request
        from app.modules.approvals.service import create_approval_request

        await create_approval_request(db, tenant_id, tx.id, initiated_by)

    await db.refresh(tx)
    return tx


async def withdraw(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    account_id: uuid.UUID,
    amount: Decimal,
    currency: str,
    idempotency_key: str,
    initiated_by: uuid.UUID,
) -> Transaction:
    existing = await _check_idempotency(db, tenant_id, idempotency_key)
    if existing:
        return existing

    account = await _lock_account(db, tenant_id, account_id)

    if account.balance < amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    requires_approval = _needs_approval(tenant_id, amount)
    status = (
        TransactionStatus.PENDING_APPROVAL
        if requires_approval
        else TransactionStatus.COMPLETED
    )

    tx = Transaction(
        tenant_id=tenant_id,
        idempotency_key=idempotency_key,
        tx_type=TransactionType.WITHDRAWAL,
        amount=amount,
        currency=currency,
        source_account_id=account_id,
        dest_account_id=None,
        status=status,
        initiated_by=initiated_by,
    )
    db.add(tx)
    await db.flush()

    if not requires_approval:
        account.balance -= amount
        account.version += 1
        entry = LedgerEntry(
            tenant_id=tenant_id,
            transaction_id=tx.id,
            account_id=account_id,
            entry_type=EntryType.DEBIT,
            amount=amount,
            balance_after=account.balance,
        )
        db.add(entry)
        await db.flush()
    else:
        from app.modules.approvals.service import create_approval_request

        await create_approval_request(db, tenant_id, tx.id, initiated_by)

    await db.refresh(tx)
    return tx


async def transfer(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    source_account_id: uuid.UUID,
    dest_account_id: uuid.UUID,
    amount: Decimal,
    currency: str,
    idempotency_key: str,
    initiated_by: uuid.UUID,
) -> Transaction:
    if source_account_id == dest_account_id:
        raise HTTPException(
            status_code=400, detail="Source and destination cannot be the same"
        )

    existing = await _check_idempotency(db, tenant_id, idempotency_key)
    if existing:
        return existing

    # Lock both accounts in a consistent order to avoid deadlocks
    ids = sorted([source_account_id, dest_account_id])
    acct_a = await _lock_account(db, tenant_id, ids[0])
    acct_b = await _lock_account(db, tenant_id, ids[1])

    source = acct_a if acct_a.id == source_account_id else acct_b
    dest = acct_b if acct_b.id == dest_account_id else acct_a

    if source.balance < amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    requires_approval = _needs_approval(tenant_id, amount)
    status = (
        TransactionStatus.PENDING_APPROVAL
        if requires_approval
        else TransactionStatus.COMPLETED
    )

    tx = Transaction(
        tenant_id=tenant_id,
        idempotency_key=idempotency_key,
        tx_type=TransactionType.TRANSFER,
        amount=amount,
        currency=currency,
        source_account_id=source_account_id,
        dest_account_id=dest_account_id,
        status=status,
        initiated_by=initiated_by,
    )
    db.add(tx)
    await db.flush()

    if not requires_approval:
        source.balance -= amount
        source.version += 1
        dest.balance += amount
        dest.version += 1

        debit_entry = LedgerEntry(
            tenant_id=tenant_id,
            transaction_id=tx.id,
            account_id=source_account_id,
            entry_type=EntryType.DEBIT,
            amount=amount,
            balance_after=source.balance,
        )
        credit_entry = LedgerEntry(
            tenant_id=tenant_id,
            transaction_id=tx.id,
            account_id=dest_account_id,
            entry_type=EntryType.CREDIT,
            amount=amount,
            balance_after=dest.balance,
        )
        db.add_all([debit_entry, credit_entry])
        await db.flush()
    else:
        from app.modules.approvals.service import create_approval_request

        await create_approval_request(db, tenant_id, tx.id, initiated_by)

    await db.refresh(tx)
    return tx


async def get_history(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    account_id: uuid.UUID,
    skip: int = 0,
    limit: int = 50,
) -> list[LedgerEntry]:
    stmt = (
        select(LedgerEntry)
        .where(
            LedgerEntry.tenant_id == tenant_id,
            LedgerEntry.account_id == account_id,
        )
        .order_by(LedgerEntry.created_at.desc())
        .offset(skip)
        .limit(limit)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())
