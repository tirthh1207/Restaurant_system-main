# app/modules/inventory/schemas.py

from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ── Supplier ──────────────────────────────────────────────────────────────────

class SupplierCreate(BaseModel):
    name:         str           = Field(..., min_length=1, max_length=200)
    contact_name: Optional[str] = None
    phone:        Optional[str] = None
    email:        Optional[str] = None
    address:      Optional[str] = None
    gstin:        Optional[str] = None


class SupplierRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:           UUID
    name:         str
    contact_name: Optional[str]
    phone:        Optional[str]
    email:        Optional[str]
    is_active:    bool


# ── Ingredient ────────────────────────────────────────────────────────────────

class IngredientCreate(BaseModel):
    name:          str     = Field(..., min_length=1, max_length=200)
    unit:          str     = Field(..., description="kg|gram|litre|ml|piece|dozen")
    reorder_level: Decimal = Field(default=Decimal("0.000"), ge=0)
    cost_per_unit: Optional[Decimal] = Field(None, gt=0)
    supplier_id:   Optional[UUID]    = None


class IngredientUpdate(BaseModel):
    reorder_level: Optional[Decimal] = Field(None, ge=0)
    cost_per_unit: Optional[Decimal] = Field(None, gt=0)
    supplier_id:   Optional[UUID]    = None
    is_active:     Optional[bool]    = None


class IngredientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:               UUID
    name:             str
    unit:             str
    current_stock:    Decimal
    reorder_level:    Decimal
    is_below_reorder: bool
    cost_per_unit:    Optional[Decimal]
    is_active:        bool


# ── Stock Adjustment ──────────────────────────────────────────────────────────

class StockAdjustment(BaseModel):
    """
    Manual stock correction — wastage, spillage, opening stock entry.
    quantity_change is signed: positive = add, negative = remove.
    """
    ingredient_id:   UUID
    quantity_change: Decimal = Field(..., description="Positive or negative")
    entry_type:      str     = Field(
                                 ...,
                                 pattern="^(wastage|adjustment|opening)$"
                               )
    notes:           Optional[str] = None


class StockLedgerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:               UUID
    ingredient_id:    UUID
    quantity_change:  Decimal
    entry_type:       str
    order_id:         Optional[UUID]
    purchase_order_id: Optional[UUID]
    notes:            Optional[str]
    created_at:       str


# ── Recipe ────────────────────────────────────────────────────────────────────

class RecipeItemCreate(BaseModel):
    ingredient_id: UUID
    quantity:      Decimal = Field(..., gt=0)


class RecipeCreate(BaseModel):
    menu_item_id: UUID
    notes:        Optional[str] = None
    items:        List[RecipeItemCreate] = Field(..., min_length=1)


class RecipeItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:            UUID
    ingredient_id: UUID
    quantity:      Decimal


class RecipeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:           UUID
    menu_item_id: UUID
    is_active:    bool
    notes:        Optional[str]
    items:        List[RecipeItemRead] = []


# ── Purchase Order ────────────────────────────────────────────────────────────

class PurchaseOrderItemCreate(BaseModel):
    ingredient_id:    UUID
    quantity_ordered: Decimal = Field(..., gt=0)
    unit_cost:        Decimal = Field(..., gt=0)


class PurchaseOrderCreate(BaseModel):
    supplier_id: UUID
    notes:       Optional[str] = None
    items:       List[PurchaseOrderItemCreate] = Field(..., min_length=1)


class POReceiptItem(BaseModel):
    """Actual quantities received — may differ from ordered."""
    purchase_order_item_id: UUID
    quantity_received:      Decimal = Field(..., gt=0)


class POReceipt(BaseModel):
    items: List[POReceiptItem] = Field(..., min_length=1)
    notes: Optional[str] = None


class PurchaseOrderItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:                UUID
    ingredient_id:     UUID
    quantity_ordered:  Decimal
    quantity_received: Optional[Decimal]
    unit_cost:         Decimal


class PurchaseOrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:           UUID
    po_number:    str
    supplier_id:  UUID
    status:       str
    total_amount: Optional[Decimal]
    notes:        Optional[str]
    items:        List[PurchaseOrderItemRead] = []