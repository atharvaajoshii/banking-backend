"""Customer service layer."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.customers.models import Customer, KYCStatus


async def create_customer(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    full_name: str,
    email: str,
    phone: str,
) -> Customer:
    customer = Customer(
        tenant_id=tenant_id,
        full_name=full_name,
        email=email,
        phone=phone,
        kyc_status=KYCStatus.PENDING,
    )
    db.add(customer)
    await db.flush()
    await db.refresh(customer)
    return customer


async def get_customer(
    db: AsyncSession, tenant_id: uuid.UUID, customer_id: uuid.UUID
) -> Customer | None:
    stmt = select(Customer).where(
        Customer.tenant_id == tenant_id,
        Customer.id == customer_id,
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def search_customers(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    q: str | None = None,
    skip: int = 0,
    limit: int = 20,
) -> list[Customer]:
    stmt = select(Customer).where(Customer.tenant_id == tenant_id)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(
            Customer.full_name.ilike(pattern)
            | Customer.email.ilike(pattern)
            | Customer.phone.ilike(pattern)
        )
    stmt = stmt.offset(skip).limit(limit).order_by(Customer.created_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def update_kyc_status(
    db: AsyncSession,
    tenant_id: uuid.UUID,
    customer_id: uuid.UUID,
    new_status: KYCStatus,
) -> Customer | None:
    customer = await get_customer(db, tenant_id, customer_id)
    if customer is None:
        return None
    customer.kyc_status = new_status
    await db.flush()
    await db.refresh(customer)
    return customer
