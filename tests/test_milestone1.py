"""End-to-end Milestone 1 verification against live Neon DB.

Tests the full happy-path:
  1. Customer creation
  2. Account opening (with min-balance check)
  3. Deposit
  4. High-value transfer → PENDING_APPROVAL
  5. Maker-checker approval → double-entry ledger
  6. Balance verification
  7. Tenant isolation
"""

import uuid

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

BANK_A = "11111111-1111-1111-1111-111111111111"
BANK_B = "22222222-2222-2222-2222-222222222222"
MAKER = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
CHECKER = "bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    from app.core.database import create_tables, dispose_engine

    await create_tables()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    await dispose_engine()


def headers_a(employee: str = MAKER) -> dict:
    return {"X-Tenant-ID": BANK_A, "X-Employee-ID": employee}


def headers_b(employee: str = MAKER) -> dict:
    return {"X-Tenant-ID": BANK_B, "X-Employee-ID": employee}


@pytest.mark.anyio
async def test_full_milestone1_flow(client: AsyncClient) -> None:
    # ── 1. Create customer for Bank A ────────────────────────────────
    unique = uuid.uuid4().hex[:8]
    resp = await client.post(
        "/api/v1/customers/",
        json={
            "full_name": f"Test User {unique}",
            "email": f"test_{unique}@example.com",
            "phone": "9876543210",
        },
        headers=headers_a(),
    )
    assert resp.status_code == 201, resp.text
    customer = resp.json()
    customer_id = customer["id"]
    assert customer["kyc_status"] == "PENDING"
    print(f"✓ Customer created: {customer_id}")

    # ── 2. Open account with initial deposit ─────────────────────────
    resp = await client.post(
        "/api/v1/accounts/",
        json={
            "customer_id": customer_id,
            "initial_deposit": "5000.0000",
            "currency": "INR",
        },
        headers=headers_a(),
    )
    assert resp.status_code == 201, resp.text
    account1 = resp.json()
    account1_id = account1["id"]
    assert account1["balance"] == "5000.0000"
    print(f"✓ Account 1 opened: {account1_id} with balance {account1['balance']}")

    # Verify min balance rejection (Bank A min = 1000)
    resp = await client.post(
        "/api/v1/accounts/",
        json={
            "customer_id": customer_id,
            "initial_deposit": "500.0000",
            "currency": "INR",
        },
        headers=headers_a(),
    )
    assert resp.status_code == 400
    print("✓ Min balance check works – rejected deposit of 500")

    # Open second account for transfer target
    resp = await client.post(
        "/api/v1/accounts/",
        json={
            "customer_id": customer_id,
            "initial_deposit": "2000.0000",
            "currency": "INR",
        },
        headers=headers_a(),
    )
    assert resp.status_code == 201
    account2 = resp.json()
    account2_id = account2["id"]
    print(f"✓ Account 2 opened: {account2_id}")

    # ── 3. Small deposit (under threshold, auto-completes) ───────────
    dep_key = f"dep-{uuid.uuid4().hex[:8]}"
    resp = await client.post(
        "/api/v1/transactions/deposit",
        json={
            "account_id": account1_id,
            "amount": "10000.0000",
            "currency": "INR",
            "idempotency_key": dep_key,
        },
        headers=headers_a(),
    )
    assert resp.status_code == 201, resp.text
    deposit = resp.json()
    assert deposit["status"] == "COMPLETED"
    print(f"✓ Deposit completed: {deposit['amount']}, status={deposit['status']}")

    # Verify idempotency – same key returns same tx
    resp2 = await client.post(
        "/api/v1/transactions/deposit",
        json={
            "account_id": account1_id,
            "amount": "10000.0000",
            "currency": "INR",
            "idempotency_key": dep_key,
        },
        headers=headers_a(),
    )
    assert resp2.status_code == 201
    assert resp2.json()["id"] == deposit["id"]
    print("✓ Idempotency check passed")

    # ── 4. High-value transfer → PENDING_APPROVAL ────────────────────
    # Bank A threshold = 50000, so 60000 should trigger approval
    # First deposit enough balance
    resp = await client.post(
        "/api/v1/transactions/deposit",
        json={
            "account_id": account1_id,
            "amount": "49000.0000",
            "currency": "INR",
            "idempotency_key": f"big-dep-{uuid.uuid4().hex[:8]}",
        },
        headers=headers_a(),
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "COMPLETED"

    transfer_key = f"xfer-{uuid.uuid4().hex[:8]}"
    resp = await client.post(
        "/api/v1/transactions/transfer",
        json={
            "source_account_id": account1_id,
            "dest_account_id": account2_id,
            "amount": "60000.0000",
            "currency": "INR",
            "idempotency_key": transfer_key,
        },
        headers=headers_a(),
    )
    assert resp.status_code == 201, resp.text
    transfer_tx = resp.json()
    assert transfer_tx["status"] == "PENDING_APPROVAL"
    print("✓ High-value transfer → PENDING_APPROVAL (amount=60000)")

    # ── 5. Approval flow (maker-checker) ─────────────────────────────
    # Get pending approvals
    resp = await client.get("/api/v1/approvals/pending", headers=headers_a())
    assert resp.status_code == 200
    pending = resp.json()
    approval_id = None
    for p in pending:
        if p["transaction_id"] == transfer_tx["id"]:
            approval_id = p["id"]
            break
    assert approval_id is not None, "Approval request not found"
    print(f"✓ Found pending approval: {approval_id}")

    # Maker tries to approve own tx → should fail
    resp = await client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        json={"remarks": "self-approve"},
        headers=headers_a(MAKER),
    )
    assert resp.status_code == 403
    print("✓ Maker cannot approve own transaction")

    # Checker approves
    resp = await client.post(
        f"/api/v1/approvals/{approval_id}/approve",
        json={"remarks": "Looks good"},
        headers=headers_a(CHECKER),
    )
    assert resp.status_code == 200, resp.text
    approval = resp.json()
    assert approval["status"] == "APPROVED"
    print(f"✓ Checker approved – status={approval['status']}")

    # ── 6. Verify balances via ledger ────────────────────────────────
    resp = await client.get(
        f"/api/v1/accounts/{account1_id}", headers=headers_a()
    )
    assert resp.status_code == 200
    acct1_final = resp.json()

    resp = await client.get(
        f"/api/v1/accounts/{account2_id}", headers=headers_a()
    )
    assert resp.status_code == 200
    acct2_final = resp.json()

    # Account 1: started 5000, deposited 10000+49000, transferred out 60000 = 4000
    from decimal import Decimal

    expected_acct1 = Decimal("4000.0000")
    actual_acct1 = Decimal(acct1_final["balance"])
    assert actual_acct1 == expected_acct1, (
        f"Account 1 balance mismatch: {actual_acct1} != {expected_acct1}"
    )
    print(f"✓ Account 1 balance correct: {actual_acct1}")

    # Account 2: started 2000, received 60000 = 62000
    expected_acct2 = Decimal("62000.0000")
    actual_acct2 = Decimal(acct2_final["balance"])
    assert actual_acct2 == expected_acct2, (
        f"Account 2 balance mismatch: {actual_acct2} != {expected_acct2}"
    )
    print(f"✓ Account 2 balance correct: {actual_acct2}")

    # Verify ledger entries exist
    resp = await client.get(
        f"/api/v1/transactions/history/{account1_id}",
        headers=headers_a(),
    )
    assert resp.status_code == 200
    ledger = resp.json()
    assert len(ledger) >= 3  # deposit, deposit, debit from transfer
    print(f"✓ Ledger has {len(ledger)} entries for account 1")

    # ── 7. Tenant isolation ──────────────────────────────────────────
    # Bank B should NOT see Bank A's customer
    resp = await client.get(
        f"/api/v1/customers/{customer_id}", headers=headers_b()
    )
    assert resp.status_code == 404
    print("✓ Tenant isolation verified – Bank B cannot see Bank A's customer")

    # Bank B should NOT see Bank A's account
    resp = await client.get(
        f"/api/v1/accounts/{account1_id}", headers=headers_b()
    )
    assert resp.status_code == 404
    print("✓ Tenant isolation verified – Bank B cannot see Bank A's account")

    print("\n" + "=" * 60)
    print("  ✅ ALL MILESTONE 1 CHECKS PASSED")
    print("=" * 60)
