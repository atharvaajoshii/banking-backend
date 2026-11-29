"""Account service layer."""

import uuid
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.accounts.models import Account, AccountStatus
from app.shared.interfaces.bank_config_provider import BankConfigProvider


def _generate_account_number() -> str:
    """Generate a unique account number (simple UUID-based for now)."""
    return "ACC" + uuid.uuid4().hex[:12].upper()


async def open_account(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    customer_id: uuid.UUID,
    initial_deposit: Decimal,
    currency: str = "INR",
    product_id: uuid.UUID | None = None,
) -> Account:
    rules = BankConfigProvider.get_rules(tenant_id)

    if initial_deposit < rules.savings_min_balance:
        from fastapi import HTTPException

        raise HTTPException(
            status_code=400,
            detail=(
                f"Initial deposit {initial_deposit} is below minimum balance "
                f"{rules.savings_min_balance} for this bank."
            ),
        )

    account = Account(
        tenant_id=tenant_id,
        customer_id=customer_id,
        product_id=product_id,
        account_number=_generate_account_number(),
        currency=currency or rules.currency,
        balance=initial_deposit,
        status=AccountStatus.ACTIVE,
        version=1,
    )
    db.add(account)
    await db.flush()
    await db.refresh(account)
    return account


async def get_account(
    db: AsyncSession, tenant_id: uuid.UUID, account_id: uuid.UUID
) -> Account | None:
    stmt = select(Account).where(
        Account.tenant_id == tenant_id,
        Account.id == account_id,
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_accounts_by_customer(
    db: AsyncSession, tenant_id: uuid.UUID, customer_id: uuid.UUID
) -> list[Account]:
    stmt = (
        select(Account)
        .where(Account.tenant_id == tenant_id, Account.customer_id == customer_id)
        .order_by(Account.created_at.desc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def update_account_status(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    account_id: uuid.UUID,
    new_status: AccountStatus,
) -> Account | None:
    account = await get_account(db, tenant_id, account_id)
    if account is None:
        return None
    if account.status == AccountStatus.CLOSED:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Cannot modify a closed account.")
    account.status = new_status
    await db.flush()
    await db.refresh(account)
    return account
