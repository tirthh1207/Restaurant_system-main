"""
Role: Service Layer (Business Logic & Data Access)

This module handles database operations (CRUD) for Categories and Menu Items.
It acts as the bridge between the API routes and the SQLAlchemy models.
"""

import uuid
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from . import models, schemas


# ---------------------------
# Category Operations
# ---------------------------

def get_category_by_name(db: Session, name: str) -> Optional[models.Category]:
    """Retrieves a category by its name."""
    return db.query(models.Category).filter(models.Category.name == name).first()

def get_categories(db: Session, skip: int = 0, limit: int = 100) -> List[models.Category]:
    """Retrieves a list of categories."""
    return db.query(models.Category).offset(skip).limit(limit).all()

def create_category(db: Session, category: schemas.CategoryCreate) -> models.Category:
    """Creates a new category in the database."""
    db_category = models.Category(name=category.name, description=category.description)
    db.add(db_category)
    try:
        db.commit()
        db.refresh(db_category)
        return db_category
    except IntegrityError:
        db.rollback()
        raise ValueError(f"Category with name '{category.name}' already exists.")


# ---------------------------
# Menu Item Operations
# ---------------------------

def get_item(db: Session, item_id: str) -> Optional[models.MenuItem]:
    """Retrieves a menu item by its ID."""
    return db.query(models.MenuItem).filter(models.MenuItem.id == item_id).first()

def get_items(db: Session, skip: int = 0, limit: int = 100) -> List[models.MenuItem]:
    """Retrieves a list of menu items."""
    return db.query(models.MenuItem).offset(skip).limit(limit).all()

def create_item(db: Session, item: schemas.MenuItemCreate) -> models.MenuItem:
    """Creates a new menu item, associating it with a category.
    If the category does not exist, it is created.
    """
    # 1. Ensure Category exists
    category = get_category_by_name(db, item.category_name)
    if not category:
        category = create_category(db, schemas.CategoryCreate(name=item.category_name))

    # 2. Generate ID
    clean_name = item.name.lower().replace(" ", "_").replace("'", "")
    item_id = f"{item.category_name.lower().replace(' ', '_')}_{clean_name}_{uuid.uuid4().hex[:6]}"

    # 3. Create Item
    db_item = models.MenuItem(
        id=item_id,
        name=item.name,
        description=item.description,
        price=item.price,
        image=item.image,
        available=item.available,
        category_id=category.id
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_item)
    return db_item

def update_item(db: Session, item_id: str, item_update: schemas.MenuItemUpdate) -> Optional[models.MenuItem]:
    """Updates an existing menu item."""
    db_item = get_item(db, item_id)
    if not db_item:
        return None

    update_data = item_update.model_dump(exclude_unset=True)
    
    # Handle category name change if provided
    if "category_name" in update_data:
        cat_name = update_data.pop("category_name")
        category = get_category_by_name(db, cat_name)
        if not category:
            category = create_category(db, schemas.CategoryCreate(name=cat_name))
        db_item.category_id = category.id

    for key, value in update_data.items():
        setattr(db_item, key, value)

    db.commit()
    db.refresh(db_item)
    return db_item

def delete_item(db: Session, item_id: str) -> bool:
    """Deletes a menu item by ID."""
    db_item = get_item(db, item_id)
    if not db_item:
        return False
    
    db.delete(db_item)
    db.commit()
    return True