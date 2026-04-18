"""
Role: Data Validation Layer

This module defines the Pydantic schemas used for validating data coming in
and out of the FastAPI application.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List


class MenuItemBase(BaseModel):
    """Base schema for Menu Item."""
    name: str
    description: Optional[str] = ""
    price: float = Field(..., ge=0)
    image: Optional[str] = ""
    available: bool = True


class MenuItemCreate(MenuItemBase):
    """Schema for creating a Menu Item. Requires a category name."""
    category_name: str


class MenuItemUpdate(BaseModel):
    """Schema for updating a Menu Item. All fields are optional."""
    name: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = Field(None, ge=0)
    image: Optional[str] = None
    available: Optional[bool] = None
    category_name: Optional[str] = None


class MenuItemRead(MenuItemBase):
    """Schema for reading a Menu Item (used in API responses)."""
    id: str
    category_id: int

    model_config = ConfigDict(from_attributes=True)


class CategoryBase(BaseModel):
    """Base schema for Category."""
    name: str
    description: Optional[str] = ""


class CategoryCreate(CategoryBase):
    """Schema for creating a Category."""
    pass


class CategoryRead(CategoryBase):
    """Schema for reading a Category, includes the associated items."""
    id: int
    items: List[MenuItemRead] = []

    model_config = ConfigDict(from_attributes=True)
