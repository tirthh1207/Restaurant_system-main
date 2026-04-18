# app/modules/customers/loyalty.py

"""
Loyalty points business logic.

Rules (matching your original logic, corrected):
  Earn:   floor(amount / 100) points per transaction
          Every ₹100 spent = 1 point
  Redeem: 1 point = ₹10 discount

Design decisions vs original code:
  - Decimal everywhere, no float
  - DB-backed, not JSON file
  - Wipe-on-redeem removed — customers redeem what they choose
  - Max redemption per order is a configurable cap, not a silent wipe
  - All mutations return the updated account, never raw dicts
"""

import math
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.customers.models import LoyaltyAccount, LoyaltyTransaction
from app.modules.customers.repository import (
    CustomerRepository, LoyaltyRepository
)


# ── Constants ─────────────────────────────────────────────────────────────────

POINTS_PER_100_RUPEES: int     = 1
RUPEES_PER_POINT:      Decimal = Decimal("10.00")

# Maximum % of bill payable via points redemption
# Prevents entire bill being wiped by points
MAX_REDEMPTION_PERCENT: Decimal = Decimal("20")


def points_for_amount(amount: Decimal) -> int:
    """
    Calculate points earned for a given transaction amount.
    floor(amount / 100) × POINTS_PER_100_RUPEES
    """
    if amount <= 0:
        return 0
    return math.floor(amount / Decimal("100")) * POINTS_PER_100_RUPEES


def redemption_value(points: int) -> Decimal:
    """Convert points to rupee discount value."""
    return Decimal(str(points)) * RUPEES_PER_POINT


def max_redeemable_points(
    current_points: int,
    order_total:    Decimal,
) -> int:
    """
    Maximum points a customer can redeem on an order.

    Caps at the lesser of:
    1. Their actual balance
    2. MAX_REDEMPTION_PERCENT % of the order total
       (prevents full bill being offset by points)
    """
    max_discount = (order_total * MAX_REDEMPTION_PERCENT / Decimal("100"))
    max_by_cap   = math.floor(max_discount / RUPEES_PER_POINT)
    return min(current_points, max_by_cap)


class LoyaltyService:

    def __init__(self, db: Session):
        self.db            = db
        self.customer_repo = CustomerRepository(db)
        self.loyalty_repo  = LoyaltyRepository(db)

    def get_or_create_account(self, customer_id: UUID) -> LoyaltyAccount:
        account = self.loyalty_repo.get_by_customer(customer_id)
        if not account:
            account = self.loyalty_repo.create_account(customer_id)
            self.db.flush()
        return account

    def award_points(
        self,
        customer_id:  UUID,
        order_id:     UUID,
        order_amount: Decimal,
        recorded_by:  UUID,
    ) -> LoyaltyAccount:
        """
        Award points after a successful order payment.
        Called by orders module when order transitions to PAID.
        """
        if order_amount <= 0:
            raise ValueError("Order amount must be positive to award points")

        account       = self.get_or_create_account(customer_id)
        points_earned = points_for_amount(order_amount)

        if points_earned == 0:
            return account   # Order too small to earn points — no-op

        self._apply_transaction(
            account=account,
            transaction_type="earned",
            points_delta=points_earned,
            order_id=order_id,
            order_amount=order_amount,
            recorded_by=recorded_by,
            note=f"Earned from order payment of ₹{order_amount}",
        )

        account.total_earned += points_earned
        account.total_spent  += order_amount
        account.total_visits += 1

        self.db.commit()
        self.db.refresh(account)
        return account

    def redeem_points(
        self,
        customer_id:     UUID,
        points_to_redeem: int,
        order_id:         UUID,
        order_total:      Decimal,
        recorded_by:      UUID,
    ) -> tuple[LoyaltyAccount, Decimal]:
        """
        Redeem points against an order.

        Returns:
            Tuple of (updated account, discount_amount in Decimal)

        Raises:
            ValueError: insufficient points, exceeds cap, or invalid amount
        """
        account = self.loyalty_repo.get_by_customer(customer_id)
        if not account:
            raise ValueError(
                f"No loyalty account found for customer {customer_id}"
            )

        if points_to_redeem <= 0:
            raise ValueError("Points to redeem must be a positive integer")

        if points_to_redeem > account.current_points:
            raise ValueError(
                f"Insufficient points. "
                f"Available: {account.current_points}, "
                f"Requested: {points_to_redeem}"
            )

        # Enforce redemption cap
        allowed = max_redeemable_points(account.current_points, order_total)
        if points_to_redeem > allowed:
            raise ValueError(
                f"Redemption exceeds allowed cap. "
                f"Maximum redeemable on this order: {allowed} points "
                f"(₹{redemption_value(allowed)}). "
                f"Cap is {MAX_REDEMPTION_PERCENT}% of order total."
            )

        discount = redemption_value(points_to_redeem)

        self._apply_transaction(
            account=account,
            transaction_type="redeemed",
            points_delta=-points_to_redeem,
            order_id=order_id,
            order_amount=order_total,
            recorded_by=recorded_by,
            note=f"Redeemed {points_to_redeem} points for ₹{discount} discount",
        )

        account.total_redeemed += points_to_redeem

        self.db.commit()
        self.db.refresh(account)
        return account, discount

    def manual_adjustment(
        self,
        customer_id:  UUID,
        points_delta: int,
        note:         str,
        recorded_by:  UUID,
    ) -> LoyaltyAccount:
        """
        Admin-initiated points adjustment.
        points_delta can be positive (award) or negative (deduct).
        """
        account = self.get_or_create_account(customer_id)

        if points_delta < 0 and abs(points_delta) > account.current_points:
            raise ValueError(
                f"Cannot deduct {abs(points_delta)} points — "
                f"account only has {account.current_points}"
            )

        self._apply_transaction(
            account=account,
            transaction_type="manual",
            points_delta=points_delta,
            recorded_by=recorded_by,
            note=note,
        )

        self.db.commit()
        self.db.refresh(account)
        return account

    def get_account(self, customer_id: UUID) -> LoyaltyAccount:
        account = self.loyalty_repo.get_by_customer(customer_id)
        if not account:
            raise ValueError(
                f"No loyalty account for customer {customer_id}"
            )
        return account

    def get_transaction_history(
        self,
        customer_id: UUID,
        skip:        int = 0,
        limit:       int = 50,
    ) -> list[LoyaltyTransaction]:
        account = self.loyalty_repo.get_by_customer(customer_id)
        if not account:
            raise ValueError(f"No loyalty account for customer {customer_id}")
        return self.loyalty_repo.get_transactions(
            account.id, skip=skip, limit=limit
        )

    # ── Internal ──────────────────────────────────────────────────────────────

    def _apply_transaction(
        self,
        account:          LoyaltyAccount,
        transaction_type: str,
        points_delta:     int,
        recorded_by:      UUID,
        note:             str        = "",
        order_id:         UUID | None = None,
        order_amount:     Decimal | None = None,
    ) -> LoyaltyTransaction:
        """
        Writes a ledger entry and updates the cached balance atomically.
        Caller is responsible for committing.
        """
        txn = LoyaltyTransaction(
            account_id=account.id,
            transaction_type=transaction_type,
            points_delta=points_delta,
            order_id=order_id,
            order_amount=order_amount,
            note=note,
            recorded_by=recorded_by,
        )
        self.db.add(txn)

        # Update cached balance
        account.current_points += points_delta

        # Sanity check — points can never go negative
        if account.current_points < 0:
            raise ValueError(
                "Points balance cannot go negative. "
                "This is a logic error — investigate immediately."
            )

        self.db.flush()
        return txn