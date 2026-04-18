"""
Role: API Presentation Layer

This module defines the FastAPI routes (endpoints) for interacting with the menu system.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from . import schemas, service, models
from .models import get_db

router = APIRouter()

# ---------------------------
# Items Routes
# ---------------------------

@router.post("/items", response_model=schemas.MenuItemRead, status_code=status.HTTP_201_CREATED)
def create_item(item: schemas.MenuItemCreate, db: Session = Depends(get_db)):
    """Create a new menu item."""
    return service.create_item(db=db, item=item)


@router.get("/items", response_model=List[schemas.MenuItemRead])
def read_items(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Retrieve a list of menu items."""
    return service.get_items(db, skip=skip, limit=limit)


@router.get("/items/{item_id}", response_model=schemas.MenuItemRead)
def read_item(item_id: str, db: Session = Depends(get_db)):
    """Retrieve a specific menu item by ID."""
    db_item = service.get_item(db, item_id=item_id)
    if db_item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return db_item


@router.put("/items/{item_id}", response_model=schemas.MenuItemRead)
def update_item(item_id: str, item: schemas.MenuItemUpdate, db: Session = Depends(get_db)):
    """Update a specific menu item by ID."""
    db_item = service.update_item(db, item_id, item)
    if db_item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return db_item


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: str, db: Session = Depends(get_db)):
    """Delete a specific menu item by ID."""
    success = service.delete_item(db, item_id)
    if not success:
        raise HTTPException(status_code=404, detail="Item not found")
    return


# ---------------------------
# Categories Routes
# ---------------------------

@router.get("/categories", response_model=List[schemas.CategoryRead])
def read_categories(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Retrieve a list of all categories along with their items."""
    return service.get_categories(db, skip=skip, limit=limit)
