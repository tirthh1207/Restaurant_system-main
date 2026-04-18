# app/modules/finance/schemas.py

from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ── Invoice ───────────────────────────────────────────────────────────────────

class InvoiceRequest(BaseModel):
    order_id:      UUID
    buyer_name:    Optional[str] = None
    buyer_gstin:   Optional[str] = None
    buyer_phone:   Optional[str] = None
    buyer_address: Optional[str] = None
    is_interstate: bool          = False


class InvoiceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:              UUID
    invoice_number:  str
    invoice_type:    str
    financial_year:  str
    order_id:        UUID
    seller_name:     str
    seller_gstin:    Optional[str]
    buyer_name:      Optional[str]
    buyer_gstin:     Optional[str]
    buyer_phone:     Optional[str]
    subtotal:        Decimal
    discount:        Decimal
    taxable_amount:  Decimal
    cgst_amount:     Decimal
    sgst_amount:     Decimal
    igst_amount:     Decimal
    round_off:       Decimal
    grand_total:     Decimal
    is_interstate:   bool


# ── Expense ───────────────────────────────────────────────────────────────────

class ExpenseCreate(BaseModel):
    category:       str     = Field(..., min_length=1, max_length=50)
    description:    str     = Field(..., min_length=1, max_length=300)
    amount:         Decimal = Field(..., gt=0)
    expense_date:   str     = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    gst_amount:     Optional[Decimal] = Field(None, ge=0)
    vendor_name:    Optional[str]     = None
    vendor_gstin:   Optional[str]     = None
    payment_method: Optional[str]     = None
    reference_no:   Optional[str]     = None
    notes:          Optional[str]     = None


class ExpenseFilter(BaseModel):
    category:  Optional[str] = None
    date_from: Optional[str] = None
    date_to:   Optional[str] = None
    skip:      int           = Field(default=0, ge=0)
    limit:     int           = Field(default=50, ge=1, le=200)


class ExpenseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:             UUID
    category:       str
    description:    str
    amount:         Decimal
    expense_date:   str
    gst_amount:     Optional[Decimal]
    vendor_name:    Optional[str]
    payment_method: Optional[str]
    reference_no:   Optional[str]


# ── P&L ───────────────────────────────────────────────────────────────────────

class PLRequest(BaseModel):
    date_from: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")
    date_to:   str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")


class PLResponse(BaseModel):
    period_from:         str
    period_to:           str
    revenue:             Decimal
    cogs:                Decimal
    gross_profit:        Decimal
    gross_margin_pct:    Decimal
    operating_expenses:  Decimal
    net_profit:          Decimal
    net_margin_pct:      Decimal
    total_orders:        int
    total_discounts:     Decimal
    total_gst_collected: Decimal