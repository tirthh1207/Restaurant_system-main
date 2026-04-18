# app/modules/orders/schemas.py

from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ── Order Item ────────────────────────────────────────────────────────────────

class OrderItemAdd(BaseModel):
    menu_item_id: UUID
    quantity:     int     = Field(..., ge=1)
    notes:        Optional[str] = Field(None, max_length=300)


class OrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:             UUID
    menu_item_id:   UUID
    name:           str
    unit_price:     Decimal
    quantity:       int
    gst_percentage: Decimal
    notes:          Optional[str]
    kot_sent:       bool
    line_total:     Decimal   # computed property from model


# ── Order ─────────────────────────────────────────────────────────────────────

class OrderCreate(BaseModel):
    order_type:    str
    table_number:  Optional[str]  = None
    customer_id:   Optional[UUID] = None
    notes:         Optional[str]  = None
    items:         List[OrderItemAdd] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_table_for_dine_in(self) -> "OrderCreate":
        if self.order_type == "dine_in" and not self.table_number:
            raise ValueError("table_number is required for dine_in orders")
        return self


class OrderStatusUpdate(BaseModel):
    status: str


class DiscountApply(BaseModel):
    discount_type:  str     = Field(..., pattern="^(flat|percentage)$")
    discount_value: Decimal = Field(..., gt=0)
    reason:         Optional[str] = None


class PaymentCreate(BaseModel):
    method:         str     = Field(..., description="cash | card | upi | wallet")
    amount:         Decimal = Field(..., gt=0)
    transaction_id: Optional[str] = None


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:                  UUID
    order_number:        str
    order_type:          str
    status:              str
    table_number:        Optional[str]
    customer_id:         Optional[UUID]
    notes:               Optional[str]
    subtotal:            Optional[Decimal]
    discount:            Optional[Decimal]
    gst_amount:          Optional[Decimal]
    round_off:           Optional[Decimal]
    grand_total:         Optional[Decimal]
    items:               List[OrderItemRead] = []
    payments:            List["PaymentRead"] = []


class PaymentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:             UUID
    method:         str
    status:         str
    amount:         Decimal
    transaction_id: Optional[str]


OrderRead.model_rebuild()