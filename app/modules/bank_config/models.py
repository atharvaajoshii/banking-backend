
"""Database models for bank onboarding and configuration."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Tenant(Base):
    """Represents a bank registered on the BankCore platform."""

    __tablename__ = "tenants"

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    bank_name: Mapped[str] = mapped_column(String(255), nullable=False)
    bank_code: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        unique=True,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    configuration: Mapped["BankConfiguration | None"] = relationship(
        back_populates="tenant",
        uselist=False,
        cascade="all, delete-orphan",
    )
    account_products: Mapped[list["AccountProduct"]] = relationship(
        back_populates="tenant",
        cascade="all, delete-orphan",
    )


class BankConfiguration(Base):
    """Stores bank-specific settings and supported banking features."""

    __tablename__ = "bank_configurations"
    __table_args__ = (
        UniqueConstraint("tenant_id", name="uq_bank_configurations_tenant"),
        CheckConstraint(
            "length(default_currency) = 3",
            name="ck_bank_configurations_currency_length",
        ),
        CheckConstraint(
            "length(country_code) = 2",
            name="ck_bank_configurations_country_code_length",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    default_currency: Mapped[str] = mapped_column(
        String(3),
        default="INR",
        nullable=False,
    )
    country_code: Mapped[str] = mapped_column(
        String(2),
        default="IN",
        nullable=False,
    )
    timezone: Mapped[str] = mapped_column(
        String(64),
        default="Asia/Kolkata",
        nullable=False,
    )
    supported_features: Mapped[dict[str, bool]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )
    default_per_transaction_limit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 4),
        nullable=True,
    )
    default_daily_transaction_limit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 4),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    tenant: Mapped["Tenant"] = relationship(back_populates="configuration")


class AccountProduct(Base):
    """Represents a bank-defined account product such as Savings or Current."""

    __tablename__ = "account_products"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "product_code",
            name="uq_account_products_tenant_code",
        ),
        CheckConstraint(
            "account_type IN ('SAVINGS', 'CURRENT')",
            name="ck_account_products_account_type",
        ),
        CheckConstraint(
            "minimum_balance >= 0",
            name="ck_account_products_minimum_balance",
        ),
        CheckConstraint(
            "per_transaction_limit IS NULL OR per_transaction_limit > 0",
            name="ck_account_products_transaction_limit",
        ),
        CheckConstraint(
            "daily_transaction_limit IS NULL OR daily_transaction_limit > 0",
            name="ck_account_products_daily_limit",
        ),
        Index("ix_account_products_tenant_id", "tenant_id"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )
    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    product_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    product_code: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )
    account_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        default="INR",
        nullable=False,
    )
    minimum_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 4),
        default=Decimal("0.0000"),
        nullable=False,
    )
    per_transaction_limit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 4),
        nullable=True,
    )
    daily_transaction_limit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 4),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    tenant: Mapped["Tenant"] = relationship(back_populates="account_products")
