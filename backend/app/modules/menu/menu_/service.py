# app/modules/menu/service.py

from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.menu.repository import CategoryRepository, MenuItemRepository
from app.modules.menu.schemas import (
    CategoryCreate, MenuItemCreate, MenuItemUpdate
)
from app.modules.menu.models import Category, MenuItem


class CategoryService:

    def __init__(self, db: Session):
        self.repo = CategoryRepository(db)
        self.db   = db

    def create_category(self, data: CategoryCreate) -> Category:
        category = self.repo.create(
            name=data.name,
            description=data.description,
            sort_order=data.sort_order,
        )
        self.db.commit()
        self.db.refresh(category)
        return category

    def get_all(self, skip: int = 0, limit: int = 100) -> List[Category]:
        return self.repo.get_all(skip=skip, limit=limit)

    def get_or_create_by_name(self, name: str) -> Category:
        """
        Used by the import pipeline — gets existing or creates new category.
        Caller is responsible for committing the transaction.
        """
        existing = self.repo.get_by_name(name)
        if existing:
            return existing
        return self.repo.create(name=name, description=None, sort_order=0)


class MenuItemService:

    def __init__(self, db: Session):
        self.item_repo     = MenuItemRepository(db)
        self.category_repo = CategoryRepository(db)
        self.db            = db

    def create_item(self, data: MenuItemCreate) -> MenuItem:
        # Validate category exists
        category = self.category_repo.get_by_id(data.category_id)
        if not category:
            raise ValueError(f"Category {data.category_id} does not exist")
        if not category.is_active:
            raise ValueError(f"Category '{category.name}' is not active")

        item = self.item_repo.create(
            name=data.name,
            description=data.description,
            price=data.price,
            category_id=data.category_id,
            food_type=data.food_type,
            gst_percentage=data.gst_percentage,
            image_url=data.image_url,
        )
        self.db.commit()
        self.db.refresh(item)
        return item

    def get_item(self, item_id: UUID) -> Optional[MenuItem]:
        return self.item_repo.get_by_id(item_id)

    def get_items(
        self,
        skip: int = 0,
        limit: int = 100,
        category_id: Optional[UUID] = None,
    ) -> List[MenuItem]:
        return self.item_repo.get_all(skip=skip, limit=limit, category_id=category_id)

    def update_item(self, item_id: UUID, data: MenuItemUpdate) -> MenuItem:
        item = self.item_repo.get_by_id(item_id)
        if not item:
            raise ValueError(f"MenuItem {item_id} not found")

        update_fields = data.model_dump(exclude_unset=True)

        if "category_id" in update_fields:
            category = self.category_repo.get_by_id(update_fields["category_id"])
            if not category:
                raise ValueError("Target category does not exist")

        for field, value in update_fields.items():
            setattr(item, field, value)

        self.db.commit()
        self.db.refresh(item)
        return item

    def delete_item(self, item_id: UUID) -> None:
        item = self.item_repo.get_by_id(item_id)
        if not item:
            raise ValueError(f"MenuItem {item_id} not found")
        self.item_repo.delete(item)
        self.db.commit()