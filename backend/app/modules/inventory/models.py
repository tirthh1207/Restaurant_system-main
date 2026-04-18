# app/modules/inventory/models.py

from decimal import Decimal
from sqlalchemy import (
    Column, String, Numeric, Integer,
    Boolean, Text, ForeignKey, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.constants import StockUnit, PurchaseOrderStatus


class Supplier(Base):
    """
    A vendor from whom ingredients are purchased.
    """
    __tablename__ = "suppliers"

    name         = Column(String(200), nullable=False)
    contact_name = Column(String(200), nullable=True)
    phone        = Column(String(20),  nullable=True)
    email        = Column(String(200), nullable=True)
    address      = Column(Text,        nullable=True)
    gstin        = Column(String(20),  nullable=True)
    is_active    = Column(Boolean, default=True, nullable=False)


class Ingredient(Base):
    """
    A raw material tracked in inventory.

    Stock is always tracked in `unit` (base unit).
    e.g. Milk tracked in ml, Flour in grams, Eggs in pieces.

    current_stock is a denormalized cache — true stock is
    derived from StockLedger but we cache it here for fast reads.
    It is always updated atomically with ledger entries.
    """
    __tablename__ = "ingredients"

    name              = Column(String(200), nullable=False, unique=True)
    unit              = Column(String(20),  nullable=False)   # StockUnit
    current_stock     = Column(Numeric(12, 3), nullable=False, default=Decimal("0.000"))
    reorder_level     = Column(Numeric(12, 3), nullable=False, default=Decimal("0.000"))
    is_active         = Column(Boolean, default=True, nullable=False)

    # Cost per base unit (for COGS calculation)
    cost_per_unit     = Column(Numeric(10, 4), nullable=True)

    supplier_id       = Column(
                          UUID(as_uuid=True),
                          ForeignKey("suppliers.id", ondelete="SET NULL"),
                          nullable=True,
                        )
    supplier = relationship("Supplier")

    @property
    def is_below_reorder(self) -> bool:
        return self.current_stock <= self.reorder_level


class Recipe(Base):
    """
    Defines what ingredients a menu item consumes when sold.
    One menu item has one active recipe at a time.
    """
    __tablename__ = "recipes"

    menu_item_id = Column(
                     UUID(as_uuid=True),
                     ForeignKey("menu_items.id", ondelete="CASCADE"),
                     nullable=False,
                     unique=True,    # one recipe per menu item
                     index=True,
                   )
    is_active    = Column(Boolean, default=True, nullable=False)
    notes        = Column(Text, nullable=True)

    items = relationship(
        "RecipeItem",
        back_populates="recipe",
        cascade="all, delete-orphan",
    )


class RecipeItem(Base):
    """
    One ingredient line in a recipe.
    quantity is in the ingredient's base unit.
    """
    __tablename__ = "recipe_items"

    __table_args__ = (
        UniqueConstraint(
            "recipe_id", "ingredient_id",
            name="uq_recipe_ingredient"
        ),
    )

    recipe_id     = Column(
                      UUID(as_uuid=True),
                      ForeignKey("recipes.id", ondelete="CASCADE"),
                      nullable=False,
                      index=True,
                    )
    ingredient_id = Column(
                      UUID(as_uuid=True),
                      ForeignKey("ingredients.id", ondelete="RESTRICT"),
                      nullable=False,
                    )

    # Always in ingredient's base unit
    quantity      = Column(Numeric(12, 3), nullable=False)

    recipe     = relationship("Recipe", back_populates="items")
    ingredient = relationship("Ingredient")


class StockLedger(Base):
    """
    Immutable ledger of every stock movement.

    NEVER update or delete entries.
    Current stock = sum of all entries for an ingredient.

    entry_type:
        purchase   → stock added via PO receipt
        deduction  → stock consumed by a sold order item
        wastage    → manual write-off
        adjustment → manual correction (positive or negative)
        opening    → initial stock entry
    """
    __tablename__ = "stock_ledger"

    ingredient_id    = Column(
                         UUID(as_uuid=True),
                         ForeignKey("ingredients.id", ondelete="RESTRICT"),
                         nullable=False,
                         index=True,
                       )

    # Positive = stock in, Negative = stock out
    quantity_change  = Column(Numeric(12, 3), nullable=False)
    entry_type       = Column(String(20),     nullable=False)

    # References — nullable depending on entry_type
    order_id         = Column(UUID(as_uuid=True), nullable=True)
    order_item_id    = Column(UUID(as_uuid=True), nullable=True)
    purchase_order_id = Column(UUID(as_uuid=True), nullable=True)

    # Snapshot of cost at time of entry (for COGS)
    unit_cost        = Column(Numeric(10, 4), nullable=True)

    notes            = Column(Text, nullable=True)
    recorded_by      = Column(UUID(as_uuid=True), nullable=True)

    ingredient = relationship("Ingredient")


class PurchaseOrder(Base):
    """
    A formal restock request sent to a supplier.
    Stock is only added to inventory when status = RECEIVED.
    """
    __tablename__ = "purchase_orders"

    po_number    = Column(String(30), nullable=False, unique=True, index=True)
    supplier_id  = Column(
                     UUID(as_uuid=True),
                     ForeignKey("suppliers.id", ondelete="RESTRICT"),
                     nullable=False,
                   )
    status       = Column(
                     String(20),
                     nullable=False,
                     default=PurchaseOrderStatus.DRAFT,
                   )
    notes        = Column(Text, nullable=True)

    # Financial snapshot
    total_amount = Column(Numeric(10, 2), nullable=True)

    created_by   = Column(UUID(as_uuid=True), nullable=True)
    received_by  = Column(UUID(as_uuid=True), nullable=True)

    supplier = relationship("Supplier")
    items    = relationship(
                 "PurchaseOrderItem",
                 back_populates="purchase_order",
                 cascade="all, delete-orphan",
               )


class PurchaseOrderItem(Base):
    """One ingredient line on a purchase order."""
    __tablename__ = "purchase_order_items"

    purchase_order_id = Column(
                          UUID(as_uuid=True),
                          ForeignKey("purchase_orders.id", ondelete="CASCADE"),
                          nullable=False,
                          index=True,
                        )
    ingredient_id     = Column(
                          UUID(as_uuid=True),
                          ForeignKey("ingredients.id", ondelete="RESTRICT"),
                          nullable=False,
                        )

    quantity_ordered  = Column(Numeric(12, 3), nullable=False)
    quantity_received = Column(Numeric(12, 3), nullable=True)  # filled on receipt
    unit_cost         = Column(Numeric(10, 4), nullable=False)  # cost at time of PO

    purchase_order = relationship("PurchaseOrder", back_populates="items")
    ingredient     = relationship("Ingredient")

    @property
    def line_total(self) -> Decimal:
        return self.quantity_ordered * self.unit_cost