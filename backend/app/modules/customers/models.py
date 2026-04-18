# app/modules/customers/models.py

from decimal import Decimal
from sqlalchemy import (
    Column, String, Numeric, Integer,
    Boolean, Text, ForeignKey, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class Customer(Base):
    """
    A customer of the cafe.
    Phone is the primary lookup key — normalized to +91XXXXXXXXXX.
    """
    __tablename__ = "customers"

    name         = Column(String(200), nullable=False)
    phone        = Column(String(20),  unique=True, nullable=False, index=True)
    email        = Column(String(200), nullable=True)
    is_active    = Column(Boolean, default=True, nullable=False)
    notes        = Column(Text, nullable=True)

    loyalty_account = relationship(
        "LoyaltyAccount",
        back_populates="customer",
        uselist=False,          # one-to-one
        cascade="all, delete-orphan",
    )


class LoyaltyAccount(Base):
    """
    Loyalty points ledger account for a customer.
    current_points is a cached balance — source of truth
    is the sum of LoyaltyTransaction entries.
    """
    __tablename__ = "loyalty_accounts"

    customer_id   = Column(
                      UUID(as_uuid=True),
                      ForeignKey("customers.id", ondelete="CASCADE"),
                      nullable=False,
                      unique=True,
                      index=True,
                    )

    current_points = Column(Integer, nullable=False, default=0)
    total_earned   = Column(Integer, nullable=False, default=0)
    total_redeemed = Column(Integer, nullable=False, default=0)
    total_spent    = Column(Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    total_visits   = Column(Integer, nullable=False, default=0)

    is_active      = Column(Boolean, default=True, nullable=False)

    customer     = relationship("Customer", back_populates="loyalty_account")
    transactions = relationship(
        "LoyaltyTransaction",
        back_populates="account",
        cascade="all, delete-orphan",
    )

    @property
    def discount_value(self) -> Decimal:
        """Current redemption value in rupees."""
        from app.modules.customers.loyalty import RUPEES_PER_POINT
        return Decimal(str(self.current_points)) * RUPEES_PER_POINT


class LoyaltyTransaction(Base):
    """
    Immutable ledger entry for every loyalty points movement.
    Never update or delete — append only.

    transaction_type:
        earned      → points awarded from order payment
        redeemed    → points used for discount
        manual      → admin adjustment
        expired     → points expiry (future)
        reversed    → reversal of a prior transaction
    """
    __tablename__ = "loyalty_transactions"

    account_id       = Column(
                         UUID(as_uuid=True),
                         ForeignKey("loyalty_accounts.id", ondelete="CASCADE"),
                         nullable=False,
                         index=True,
                       )

    transaction_type = Column(String(20), nullable=False)

    # Signed: positive = points in, negative = points out
    points_delta     = Column(Integer, nullable=False)

    # Context
    order_id         = Column(UUID(as_uuid=True), nullable=True)
    order_amount     = Column(Numeric(10, 2), nullable=True)  # amount that generated points
    note             = Column(String(300), nullable=True)
    recorded_by      = Column(UUID(as_uuid=True), nullable=True)

    account = relationship("LoyaltyAccount", back_populates="transactions")