# app/modules/menu/models.py

from sqlalchemy import Column, String, Boolean, ForeignKey, Numeric, Text, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.constants import MenuItemStatus, FoodType


class Category(Base):
    __tablename__ = "categories"

    name        = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    sort_order  = Column(Integer, default=0)  # For menu ordering
    is_active   = Column(Boolean, default=True, nullable=False)

    items = relationship(
        "MenuItem",
        back_populates="category",
        lazy="select",
    )


class MenuItem(Base):
    __tablename__ = "menu_items"

    name        = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)

    # Decimal(10, 2) → max ₹99,999,999.99 — never Float
    price       = Column(Numeric(10, 2), nullable=False)

    image_url   = Column(String(500), nullable=True)
    food_type   = Column(String(20), nullable=False, default=FoodType.VEG)
    status      = Column(
                    String(20),
                    nullable=False,
                    default=MenuItemStatus.ACTIVE
                  )

    # GST slab specific to this item (overrides global default)
    gst_percentage = Column(Numeric(5, 2), nullable=False, default=5)

    category_id = Column(
                    UUID(as_uuid=True),
                    ForeignKey("categories.id", ondelete="RESTRICT"),
                    nullable=False,
                    index=True,
                  )
    category = relationship("Category", back_populates="items")

    @property
    def is_available(self) -> bool:
        return self.status == MenuItemStatus.ACTIVE