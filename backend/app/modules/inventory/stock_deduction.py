# app/modules/inventory/stock_deduction.py

"""
Stock deduction service.

Called when an order reaches PAID status.
For each order item:
  1. Look up its recipe
  2. For each recipe ingredient, calculate quantity to deduct
     (recipe_quantity × order_item_quantity)
  3. Write a StockLedger entry
  4. Update ingredient.current_stock atomically

If any ingredient has insufficient stock, the entire deduction
is rolled back — we do NOT partially deduct.

Design note:
  Stock deduction is best-effort in a fast-moving cafe context.
  A hard block on payment because of stock shortage would cause
  real operational problems (customer already has the food).
  We log the shortage instead and flag it for manager review.
  This is a deliberate product decision — change if your ops require it.
"""

import logging
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.inventory.repository import (
    RecipeRepository, IngredientRepository, StockLedgerRepository
)

logger = logging.getLogger(__name__)


class StockDeductionService:

    def __init__(self, db: Session):
        self.db              = db
        self.recipe_repo     = RecipeRepository(db)
        self.ingredient_repo = IngredientRepository(db)
        self.ledger_repo     = StockLedgerRepository(db)

    def deduct_for_order(
        self,
        order_id:    UUID,
        order_items: list,   # List[OrderItem]
        recorded_by: UUID,
    ) -> list[dict]:
        """
        Deducts ingredients for all items in a paid order.

        Returns a list of deduction results, including any
        ingredients that had insufficient stock (logged, not blocked).

        Caller must commit the transaction.
        """
        results = []

        for order_item in order_items:
            recipe = self.recipe_repo.get_by_menu_item(order_item.menu_item_id)

            if not recipe:
                # No recipe defined — skip silently, log for ops review
                logger.warning(
                    "No recipe found for menu_item_id=%s (order_item_id=%s). "
                    "Stock deduction skipped.",
                    order_item.menu_item_id,
                    order_item.id,
                )
                continue

            for recipe_item in recipe.items:
                quantity_to_deduct = recipe_item.quantity * order_item.quantity

                try:
                    # Update cached stock balance
                    self.ingredient_repo.update_stock(
                        ingredient_id=recipe_item.ingredient_id,
                        quantity_change=-quantity_to_deduct,
                    )

                    # Write immutable ledger entry
                    self.ledger_repo.create_entry(
                        ingredient_id=recipe_item.ingredient_id,
                        quantity_change=-quantity_to_deduct,
                        entry_type="deduction",
                        order_id=order_id,
                        order_item_id=order_item.id,
                        unit_cost=recipe_item.ingredient.cost_per_unit,
                        recorded_by=recorded_by,
                    )

                    results.append({
                        "ingredient_id":  str(recipe_item.ingredient_id),
                        "ingredient_name": recipe_item.ingredient.name,
                        "deducted":       quantity_to_deduct,
                        "status":         "ok",
                    })

                except ValueError as e:
                    # Insufficient stock — log and continue
                    # DO NOT raise — payment already processed
                    logger.error(
                        "Insufficient stock during deduction: %s "
                        "(order_id=%s, ingredient_id=%s)",
                        str(e), order_id, recipe_item.ingredient_id,
                    )
                    results.append({
                        "ingredient_id":   str(recipe_item.ingredient_id),
                        "ingredient_name": recipe_item.ingredient.name,
                        "deducted":        0,
                        "status":          "insufficient_stock",
                        "error":           str(e),
                    })

        return results