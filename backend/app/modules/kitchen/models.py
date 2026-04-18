# app/modules/kitchen/models.py

from sqlalchemy import Column, String, Integer, Boolean, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.constants import KOTStatus


class KOT(Base):
    """
    Kitchen Order Ticket.
    One order can have multiple KOTs (e.g. when items are added after
    the first KOT was already sent to kitchen).
    KOTs are append-only — never modified after creation.
    """
    __tablename__ = "kots"

    order_id     = Column(
                     UUID(as_uuid=True),
                     ForeignKey("orders.id", ondelete="CASCADE"),
                     nullable=False,
                     index=True,
                   )
    kot_number   = Column(String(30), nullable=False, index=True)
    status       = Column(String(20), nullable=False, default=KOTStatus.PENDING)
    station      = Column(String(50), nullable=True)   # e.g. "grill", "beverages"
    notes        = Column(Text, nullable=True)

    # Denormalized for kitchen display — kitchen doesn't join to orders
    table_number = Column(String(20), nullable=True)
    order_number = Column(String(20), nullable=False)

    items = relationship(
        "KOTItem",
        back_populates="kot",
        cascade="all, delete-orphan",
    )


class KOTItem(Base):
    """
    Individual item line on a KOT.
    Snapshots name and quantity — kitchen does not need pricing.
    """
    __tablename__ = "kot_items"

    kot_id        = Column(
                      UUID(as_uuid=True),
                      ForeignKey("kots.id", ondelete="CASCADE"),
                      nullable=False,
                      index=True,
                    )
    order_item_id = Column(
                      UUID(as_uuid=True),
                      ForeignKey("order_items.id", ondelete="CASCADE"),
                      nullable=False,
                    )

    # Snapshot — kitchen display doesn't touch menu or order tables
    name          = Column(String(200), nullable=False)
    quantity      = Column(Integer, nullable=False)
    notes         = Column(String(300), nullable=True)  # e.g. "no onion"
    is_ready      = Column(Boolean, default=False, nullable=False)

    kot = relationship("KOT", back_populates="items")