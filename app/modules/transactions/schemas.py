"""Transaction & Ledger Pydantic schemas."""

import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.modules.ledger.models import EntryType
from app.modules.transactions.models import TransactionStatus, TransactionType

# ── Transaction Schemas ──────────────────────────────────────────────

class DepositRequest(BaseModel):
    account_id: uuid.UUID
    amount: Decimal = Field(..., gt=0, decimal_places=4)
    currency: str = "INR"
    idempotency_key: str = Field(..., min_length=1, max_length=255)


class WithdrawalRequest(BaseModel):
    account_id: uuid.UUID
    amount: Decimal = Field(..., gt=0, decimal_places=4)
    currency: str = "INR"
    idempotency_key: str = Field(..., min_length=1, max_length=255)


class TransferRequest(BaseModel):
    source_account_id: uuid.UUID
    dest_account_id: uuid.UUID
    amount: Decimal = Field(..., gt=0, decimal_places=4)
    currency: str = "INR"
    idempotency_key: str = Field(..., min_length=1, max_length=255)


class TransactionRead(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    idempotency_key: str
    tx_type: TransactionType
    amount: Decimal
    currency: str
    source_account_id: uuid.UUID | None
    dest_account_id: uuid.UUID | None
    status: TransactionStatus
    initiated_by: uuid.UUID
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Ledger Schemas ───────────────────────────────────────────────────

class LedgerEntryRead(BaseModel):
    id: uuid.UUID
    tenant_id: uuid.UUID
    transaction_id: uuid.UUID
    account_id: uuid.UUID
    entry_type: EntryType
    amount: Decimal
    balance_after: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}
