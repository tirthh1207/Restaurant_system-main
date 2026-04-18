# app/modules/inventory/service.py

from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.inventory.models import Ingredient, StockLedger
from app.modules.inventory.repository import (
    IngredientRepository, StockLedgerRepository
)
from app.modules.inventory.schemas import (
    IngredientCreate, IngredientUpdate, StockAdjustment
)


class IngredientService:

    def __init__(self, db: Session):
        self.db              = db
        self.repo            = IngredientRepository(db)
        self.ledger_repo     = StockLedgerRepository(db)

    def create_ingredient(
        self,
        data:        IngredientCreate,
        recorded_by: UUID,
    ) -> Ingredient:
        existing = self.repo.get_by_name(data.name)
        if existing:
            raise ValueError(f"Ingredient '{data.name}' already exists")

        ingredient = self.repo.create(
            name=data.name,
            unit=data.unit,
            reorder_level=data.reorder_level,
            cost_per_unit=data.cost_per_unit,
            supplier_id=data.supplier_id,
            current_stock=Decimal("0.000"),
        )
        self.db.commit()
        self.db.refresh(ingredient)
        return ingredient

    def update_ingredient(
        self,
        ingredient_id: UUID,
        data:          IngredientUpdate,
    ) -> Ingredient:
        ingredient = self.repo.get_by_id(ingredient_id)
        if not ingredient:
            raise ValueError(f"Ingredient {ingredient_id} not found")

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(ingredient, field, value)

        self.db.commit()
        self.db.refresh(ingredient)
        return ingredient

    def adjust_stock(
        self,
        data:        StockAdjustment,
        recorded_by: UUID,
    ) -> Ingredient:
        """
        Manual stock adjustment — opening stock, wastage, correction.
        Always writes a ledger entry. Never direct stock mutation.
        """
        ingredient = self.repo.get_by_id(data.ingredient_id)
        if not ingredient:
            raise ValueError(f"Ingredient {data.ingredient_id} not found")

        # For negative adjustments, check sufficiency
        if data.quantity_change < 0:
            if ingredient.current_stock + data.quantity_change < 0:
                raise ValueError(
                    f"Adjustment would result in negative stock for "
                    f"'{ingredient.name}'. "
                    f"Current: {ingredient.current_stock}, "
                    f"Adjustment: {data.quantity_change}"
                )

        self.repo.update_stock(
            ingredient_id=data.ingredient_id,
            quantity_change=data.quantity_change,
        )

        self.ledger_repo.create_entry(
            ingredient_id=data.ingredient_id,
            quantity_change=data.quantity_change,
            entry_type=data.entry_type,
            notes=data.notes,
            recorded_by=recorded_by,
        )

        self.db.commit()
        self.db.refresh(ingredient)
        return ingredient

    def get_all(
        self,
        skip:          int  = 0,
        limit:         int  = 100,
        below_reorder: bool = False,
    ) -> List[Ingredient]:
        return self.repo.get_all(
            skip=skip, limit=limit, below_reorder=below_reorder
        )

    def get_stock_history(
        self,
        ingredient_id: UUID,
        skip:  int = 0,
        limit: int = 100,
    ) -> List[StockLedger]:
        ingredient = self.repo.get_by_id(ingredient_id)
        if not ingredient:
            raise ValueError(f"Ingredient {ingredient_id} not found")
        return self.ledger_repo.get_ingredient_history(
            ingredient_id=ingredient_id, skip=skip, limit=limit
        )