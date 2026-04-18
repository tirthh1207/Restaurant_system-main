# app/modules/menu/schemas.py

from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ── Category ──────────────────────────────────────────────────────────────────

class CategoryCreate(BaseModel):
    name:        str            = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    sort_order:  int            = Field(default=0, ge=0)


class CategoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:          UUID
    name:        str
    description: Optional[str]
    sort_order:  int
    is_active:   bool


class CategoryWithItems(CategoryRead):
    items: List["MenuItemRead"] = []


# ── Menu Item ──────────────────────────────────────────────────────────────────

class MenuItemCreate(BaseModel):
    name:           str             = Field(..., min_length=1, max_length=200)
    description:    Optional[str]   = None
    price:          Decimal         = Field(..., gt=0, decimal_places=2)
    category_id:    UUID
    food_type:      str             = "veg"
    gst_percentage: Decimal         = Field(default=Decimal("5.00"), ge=0)
    image_url:      Optional[str]   = None

    @field_validator("price")
    @classmethod
    def price_must_be_positive(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Price must be greater than zero")
        return v


class MenuItemUpdate(BaseModel):
    name:           Optional[str]     = Field(None, min_length=1, max_length=200)
    description:    Optional[str]     = None
    price:          Optional[Decimal] = Field(None, gt=0, decimal_places=2)
    category_id:    Optional[UUID]    = None
    food_type:      Optional[str]     = None
    gst_percentage: Optional[Decimal] = Field(None, ge=0)
    image_url:      Optional[str]     = None
    status:         Optional[str]     = None


class MenuItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:             UUID
    name:           str
    description:    Optional[str]
    price:          Decimal
    food_type:      str
    status:         str
    gst_percentage: Decimal
    image_url:      Optional[str]
    category_id:    UUID


# Required for forward reference in CategoryWithItems
CategoryWithItems.model_rebuild()