# app/modules/pos/schemas.py

from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.orders.schemas import (
    OrderCreate, OrderRead, PaymentCreate
)


# ── POS Session ───────────────────────────────────────────────────────────────

class POSSessionOpen(BaseModel):
    terminal_id:   str     = Field(..., min_length=1, max_length=50)
    opening_float: Decimal = Field(default=Decimal("0.00"), ge=0)
    notes:         Optional[str] = None


class POSSessionClose(BaseModel):
    actual_cash: Decimal = Field(..., ge=0)
    notes:       Optional[str] = None


class POSSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:               UUID
    terminal_id:      str
    opened_by:        Optional[UUID]
    closed_by:        Optional[UUID]
    opening_float:    Decimal
    is_open:          bool
    expected_cash:    Optional[Decimal]
    actual_cash:      Optional[Decimal]
    cash_discrepancy: Optional[Decimal]
    total_orders:     Optional[Decimal]
    total_sales:      Optional[Decimal]
    total_cash:       Optional[Decimal]
    total_card:       Optional[Decimal]
    total_upi:        Optional[Decimal]
    total_discounts:  Optional[Decimal]
    notes:            Optional[str]


# ── Quick Order ───────────────────────────────────────────────────────────────

class QuickOrderRequest(BaseModel):
    """
    Single endpoint to create, confirm, and bill a counter/takeaway order.
    Caller still needs to record payment separately.
    """
    order:      OrderCreate
    session_id: UUID


class QuickOrderResponse(BaseModel):
    order:   OrderRead
    session: POSSessionRead


# ── Split Payment ─────────────────────────────────────────────────────────────

class SplitPaymentRequest(BaseModel):
    """
    Allows a bill to be paid using multiple payment methods.
    e.g. ₹100 cash + ₹150 UPI
    """
    session_id: UUID
    payments:   List[PaymentCreate] = Field(..., min_length=1)


class ShiftSummary(BaseModel):
    """Returned when a session is closed."""
    session:          POSSessionRead
    orders_breakdown: List[dict]