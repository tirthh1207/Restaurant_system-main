# app/modules/inventory/recipe.py

from uuid import UUID
from sqlalchemy.orm import Session

from app.modules.inventory.models import Recipe
from app.modules.inventory.repository import RecipeRepository, IngredientRepository
from app.modules.inventory.schemas import RecipeCreate


class RecipeService:

    def __init__(self, db: Session):
        self.db             = db
        self.repo           = RecipeRepository(db)
        self.ingredient_repo = IngredientRepository(db)

    def create_recipe(self, data: RecipeCreate) -> Recipe:
        """
        Creates a recipe for a menu item.
        If one already exists, it is deactivated first.
        Only one active recipe per menu item is allowed.
        """
        # Validate all ingredients exist and are active
        for item in data.items:
            ingredient = self.ingredient_repo.get_by_id(item.ingredient_id)
            if not ingredient:
                raise ValueError(
                    f"Ingredient {item.ingredient_id} does not exist"
                )
            if not ingredient.is_active:
                raise ValueError(
                    f"Ingredient '{ingredient.name}' is inactive"
                )

        # Deactivate existing recipe
        self.repo.deactivate_existing(data.menu_item_id)

        # Create new recipe
        recipe = self.repo.create(
            menu_item_id=data.menu_item_id,
            notes=data.notes,
        )

        for item_data in data.items:
            self.repo.add_item(
                recipe_id=recipe.id,
                ingredient_id=item_data.ingredient_id,
                quantity=item_data.quantity,
            )

        self.db.commit()
        self.db.refresh(recipe)
        return recipe

    def get_recipe(self, menu_item_id: UUID) -> Recipe:
        recipe = self.repo.get_by_menu_item(menu_item_id)
        if not recipe:
            raise ValueError(
                f"No active recipe found for menu item {menu_item_id}"
            )
        return recipe