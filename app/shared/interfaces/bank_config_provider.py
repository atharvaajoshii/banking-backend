"""Mock bank configuration provider.

Returns bank-specific business rules keyed by tenant_id.
Will be replaced by Member 1's real bank_config module later.
"""

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID


@dataclass(frozen=True)
class BankRules:
    currency: str
    savings_min_balance: Decimal
    approval_threshold: Decimal


_BANK_RULES: dict[UUID, BankRules] = {
    UUID("11111111-1111-1111-1111-111111111111"): BankRules(
        currency="INR",
        savings_min_balance=Decimal("1000.0000"),
        approval_threshold=Decimal("50000.0000"),
    ),
    UUID("22222222-2222-2222-2222-222222222222"): BankRules(
        currency="INR",
        savings_min_balance=Decimal("5000.0000"),
        approval_threshold=Decimal("100000.0000"),
    ),
}

_DEFAULT_RULES = BankRules(
    currency="INR",
    savings_min_balance=Decimal("1000.0000"),
    approval_threshold=Decimal("50000.0000"),
)


class BankConfigProvider:
    """Provides bank-specific configuration for a given tenant."""

    @staticmethod
    def get_rules(tenant_id: UUID) -> BankRules:
        return _BANK_RULES.get(tenant_id, _DEFAULT_RULES)
