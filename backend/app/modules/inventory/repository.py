# app/modules/inventory/repository.py

from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.modules.inventory.models import (
    Ingredient, Recipe, RecipeItem,
    StockLedger, Supplier,
    PurchaseOrder, PurchaseOrderItem,
)
from app.core.constants import PurchaseOrderStatus


class IngredientRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, ingredient_id: UUID) -> Optional[Ingredient]:
        return (
            self.db.query(Ingredient)
            .filter(Ingredient.id == ingredient_id)
            .first()
        )

    def get_by_name(self, name: str) -> Optional[Ingredient]:
        return (
            self.db.query(Ingredient)
            .filter(Ingredient.name == name)
            .first()
        )

    def get_all(
        self,
        skip:             int  = 0,
        limit:            int  = 100,
        below_reorder:    bool = False,
    ) -> List[Ingredient]:
        q = self.db.query(Ingredient).filter(Ingredient.is_active == True)
        if below_reorder:
            q = q.filter(
                Ingredient.current_stock <= Ingredient.reorder_level
            )
        return q.offset(skip).limit(limit).all()

    def create(self, **kwargs) -> Ingredient:
        ingredient = Ingredient(**kwargs)
        self.db.add(ingredient)
        self.db.flush()
        return ingredient

    def update_stock(
        self,
        ingredient_id:   UUID,
        quantity_change: Decimal,
    ) -> None:
        """
        Atomically update cached stock balance.
        Always called alongside a StockLedger entry.
        """
        ingredient = self.get_by_id(ingredient_id)
        if not ingredient:
            raise ValueError(f"Ingredient {ingredient_id} not found")

        new_stock = ingredient.current_stock + quantity_change
        if new_stock < Decimal("0.000"):
            raise ValueError(
                f"Insufficient stock for '{ingredient.name}'. "
                f"Available: {ingredient.current_stock}, "
                f"Attempted deduction: {abs(quantity_change)}"
            )
        ingredient.current_stock = new_stock


class RecipeRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_menu_item(self, menu_item_id: UUID) -> Optional[Recipe]:
        return (
            self.db.query(Recipe)
            .options(joinedload(Recipe.items).joinedload(RecipeItem.ingredient))
            .filter(
                Recipe.menu_item_id == menu_item_id,
                Recipe.is_active == True,
            )
            .first()
        )

    def get_by_id(self, recipe_id: UUID) -> Optional[Recipe]:
        return (
            self.db.query(Recipe)
            .options(joinedload(Recipe.items))
            .filter(Recipe.id == recipe_id)
            .first()
        )

    def create(self, menu_item_id: UUID, notes: Optional[str]) -> Recipe:
        recipe = Recipe(menu_item_id=menu_item_id, notes=notes)
        self.db.add(recipe)
        self.db.flush()
        return recipe

    def deactivate_existing(self, menu_item_id: UUID) -> None:
        """Deactivate current recipe before creating a new one."""
        existing = self.get_by_menu_item(menu_item_id)
        if existing:
            existing.is_active = False

    def add_item(self, recipe_id: UUID, **kwargs) -> RecipeItem:
        item = RecipeItem(recipe_id=recipe_id, **kwargs)
        self.db.add(item)
        self.db.flush()
        return item


class StockLedgerRepository:

    def __init__(self, db: Session):
        self.db = db

    def create_entry(self, **kwargs) -> StockLedger:
        entry = StockLedger(**kwargs)
        self.db.add(entry)
        self.db.flush()
        return entry

    def get_ingredient_history(
        self,
        ingredient_id: UUID,
        skip:  int = 0,
        limit: int = 100,
    ) -> List[StockLedger]:
        return (
            self.db.query(StockLedger)
            .filter(StockLedger.ingredient_id == ingredient_id)
            .order_by(StockLedger.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )


class PurchaseOrderRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, po_id: UUID) -> Optional[PurchaseOrder]:
        return (
            self.db.query(PurchaseOrder)
            .options(
                joinedload(PurchaseOrder.items)
                .joinedload(PurchaseOrderItem.ingredient)
            )
            .filter(PurchaseOrder.id == po_id)
            .first()
        )

    def get_item_by_id(self, item_id: UUID) -> Optional[PurchaseOrderItem]:
        return (
            self.db.query(PurchaseOrderItem)
            .filter(PurchaseOrderItem.id == item_id)
            .first()
        )

    def get_all(
        self,
        status: Optional[str] = None,
        skip:   int = 0,
        limit:  int = 50,
    ) -> List[PurchaseOrder]:
        q = self.db.query(PurchaseOrder)
        if status:
            q = q.filter(PurchaseOrder.status == status)
        return q.order_by(PurchaseOrder.created_at.desc()).offset(skip).limit(limit).all()

    def create(self, **kwargs) -> PurchaseOrder:
        po = PurchaseOrder(**kwargs)
        self.db.add(po)
        self.db.flush()
        return po

    def add_item(self, **kwargs) -> PurchaseOrderItem:
        item = PurchaseOrderItem(**kwargs)
        self.db.add(item)
        self.db.flush()
        return item