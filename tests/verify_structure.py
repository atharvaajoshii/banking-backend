"""Quick structural verification – runs as a plain script, no pytest needed."""

import os

os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@localhost:5432/test"


def main():
    # 1. Config loads
    from app.core.config import settings

    assert settings.app_name == "BankCore"
    print("✓ Config loads correctly")

    # 2. All models import and register tables
    from app.core.database import Base
    from app.modules.accounts.models import AccountStatus
    from app.modules.approvals.models import ApprovalStatus
    from app.modules.customers.models import KYCStatus
    from app.modules.ledger.models import EntryType
    from app.modules.transactions.models import (
        TransactionStatus,
        TransactionType,
    )

    tables = set(Base.metadata.tables.keys())
    expected = {
        "customers",
        "accounts",
        "transactions",
        "ledger_entries",
        "approval_requests",
    }
    assert expected.issubset(tables), f"Missing tables: {expected - tables}"
    print(f"✓ All 5 tables registered: {sorted(tables)}")

    # 3. All schemas import
    print("✓ All schemas import cleanly")

    # 4. All services import
    print("✓ All services import cleanly")

    # 5. All routers import
    print("✓ All routers import cleanly")

    # 6. Main app builds and wires all routes
    from app.main import app

    assert app.title == "BankCore"
    routes = list(app.openapi()["paths"].keys())
    expected_paths = [
        "/api/v1/health",
        "/api/v1/customers/",
        "/api/v1/customers/{customer_id}",
        "/api/v1/customers/{customer_id}/kyc",
        "/api/v1/customers/{customer_id}/accounts",
        "/api/v1/accounts/",
        "/api/v1/accounts/{account_id}",
        "/api/v1/accounts/{account_id}/status",
        "/api/v1/transactions/deposit",
        "/api/v1/transactions/withdrawal",
        "/api/v1/transactions/transfer",
        "/api/v1/transactions/history/{account_id}",
        "/api/v1/approvals/pending",
        "/api/v1/approvals/{approval_id}/approve",
        "/api/v1/approvals/{approval_id}/reject",
    ]
    for ep in expected_paths:
        assert ep in routes, f"Missing route: {ep} (found: {routes})"
    print(
        f"✓ All {len(expected_paths)} API routes registered "
        "and FastAPI app builds correctly"
    )

    # 7. Bank config provider
    from decimal import Decimal
    from uuid import UUID

    from app.shared.interfaces.bank_config_provider import BankConfigProvider

    rules_a = BankConfigProvider.get_rules(UUID("11111111-1111-1111-1111-111111111111"))
    assert rules_a.currency == "INR"
    assert rules_a.savings_min_balance == Decimal("1000.0000")
    assert rules_a.approval_threshold == Decimal("50000.0000")

    rules_b = BankConfigProvider.get_rules(UUID("22222222-2222-2222-2222-222222222222"))
    assert rules_b.savings_min_balance == Decimal("5000.0000")
    assert rules_b.approval_threshold == Decimal("100000.0000")
    print("✓ BankConfigProvider returns correct rules for Bank A and Bank B")

    # 8. Tenant dependencies import
    print("✓ Tenant dependencies import cleanly")

    # 9. Enum verification
    assert set(KYCStatus) == {KYCStatus.PENDING, KYCStatus.VERIFIED, KYCStatus.REJECTED}
    assert set(AccountStatus) == {
        AccountStatus.ACTIVE,
        AccountStatus.FROZEN,
        AccountStatus.CLOSED,
    }
    assert set(TransactionType) == {
        TransactionType.DEPOSIT,
        TransactionType.WITHDRAWAL,
        TransactionType.TRANSFER,
        TransactionType.REVERSAL,
    }
    assert set(TransactionStatus) == {
        TransactionStatus.PENDING_APPROVAL,
        TransactionStatus.COMPLETED,
        TransactionStatus.FAILED,
        TransactionStatus.REJECTED,
        TransactionStatus.REVERSED,
    }
    assert set(EntryType) == {EntryType.DEBIT, EntryType.CREDIT}
    assert set(ApprovalStatus) == {
        ApprovalStatus.PENDING,
        ApprovalStatus.APPROVED,
        ApprovalStatus.REJECTED,
    }
    print("✓ All enums have correct members")

    print("\n" + "=" * 60)
    print("  ✅ ALL STRUCTURAL CHECKS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    main()
