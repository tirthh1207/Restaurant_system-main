# app/modules/pos/models.py

from decimal import Decimal
from sqlalchemy import Column, String, Numeric, Text, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy import ForeignKey

from app.core.database import Base


class POSSession(Base):
    """
    Represents one cashier shift at one terminal.

    Tracks opening float, all transactions during the session,
    and closing reconciliation.

    A session must be OPEN before any order can be billed through POS.
    Only one active session per terminal is allowed at a time.
    """
    __tablename__ = "pos_sessions"

    # ── Identity ──────────────────────────────────────────────────────────────
    terminal_id  = Column(String(50), nullable=False, index=True)
    opened_by    = Column(
                     UUID(as_uuid=True),
                     ForeignKey("staff.id", ondelete="SET NULL"),
                     nullable=True,
                   )
    closed_by    = Column(
                     UUID(as_uuid=True),
                     ForeignKey("staff.id", ondelete="SET NULL"),
                     nullable=True,
                   )

    # ── Cash Tracking ─────────────────────────────────────────────────────────
    opening_float    = Column(Numeric(10, 2), nullable=False, default=Decimal("0.00"))

    # Populated at close time
    expected_cash    = Column(Numeric(10, 2), nullable=True)  # opening_float + cash sales
    actual_cash      = Column(Numeric(10, 2), nullable=True)  # what cashier counted
    cash_discrepancy = Column(Numeric(10, 2), nullable=True)  # actual - expected

    # ── Session State ─────────────────────────────────────────────────────────
    is_open      = Column(Boolean, default=True,  nullable=False)
    notes        = Column(Text, nullable=True)

    # ── Sales Summary Snapshot (populated at close) ───────────────────────────
    total_orders       = Column(Numeric(6,  0), nullable=True)
    total_sales        = Column(Numeric(10, 2), nullable=True)
    total_cash         = Column(Numeric(10, 2), nullable=True)
    total_card         = Column(Numeric(10, 2), nullable=True)
    total_upi          = Column(Numeric(10, 2), nullable=True)
    total_discounts    = Column(Numeric(10, 2), nullable=True)