# app/modules/menu/repository.py

from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.modules.menu.models import Category, MenuItem
from app.core.constants import MenuItemStatus


class CategoryRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, category_id: UUID) -> Optional[Category]:
        return self.db.query(Category).filter(Category.id == category_id).first()

    def get_by_name(self, name: str) -> Optional[Category]:
        return self.db.query(Category).filter(Category.name == name).first()

    def get_all(self, skip: int = 0, limit: int = 100) -> List[Category]:
        return (
            self.db.query(Category)
            .filter(Category.is_active == True)
            .order_by(Category.sort_order)
            .offset(skip)
            .limit(limit)
            .all()
        )

    def create(self, name: str, description: Optional[str], sort_order: int) -> Category:
        category = Category(
            name=name,
            description=description,
            sort_order=sort_order,
        )
        self.db.add(category)
        try:
            self.db.flush()  # flush, not commit — let service control transaction
        except IntegrityError:
            self.db.rollback()
            raise ValueError(f"Category '{name}' already exists")
        return category


class MenuItemRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, item_id: UUID) -> Optional[MenuItem]:
        return self.db.query(MenuItem).filter(MenuItem.id == item_id).first()

    def get_all(
        self,
        skip: int = 0,
        limit: int = 100,
        category_id: Optional[UUID] = None,
        status: Optional[str] = None,
    ) -> List[MenuItem]:
        q = self.db.query(MenuItem)
        if category_id:
            q = q.filter(MenuItem.category_id == category_id)
        if status:
            q = q.filter(MenuItem.status == status)
        return q.offset(skip).limit(limit).all()

    def create(self, **kwargs) -> MenuItem:
        item = MenuItem(**kwargs)
        self.db.add(item)
        self.db.flush()
        return item

    def delete(self, item: MenuItem) -> None:
        self.db.delete(item)
        self.db.flush()