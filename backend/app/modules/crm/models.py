# app/modules/crm/models.py

from sqlalchemy import Column, String, Integer, Boolean, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base


class WaitlistEntry(Base):
    """
    A customer waiting for a table — the queue system.

    status:
        waiting    → in queue, not yet called
        called     → staff called them, awaiting arrival
        seated     → arrived and seated (terminal)
        cancelled  → left or removed (terminal)
        no_show    → called but didn't arrive (terminal)
    """
    __tablename__ = "waitlist_entries"

    customer_name  = Column(String(200), nullable=False)
    phone          = Column(String(20),  nullable=False, index=True)
    party_size     = Column(Integer,     nullable=False)
    status         = Column(String(20),  nullable=False, default="waiting")
    notes          = Column(Text,        nullable=True)

    # Position tracking
    queue_position = Column(Integer,     nullable=True)

    # Customer link (optional — they may not be registered)
    customer_id    = Column(
                       UUID(as_uuid=True),
                       ForeignKey("customers.id", ondelete="SET NULL"),
                       nullable=True,
                     )
    added_by       = Column(UUID(as_uuid=True), nullable=True)

    customer = relationship("Customer")


class CustomerFeedback(Base):
    """Customer feedback for an order or visit."""
    __tablename__ = "customer_feedback"

    order_id      = Column(
                      UUID(as_uuid=True),
                      ForeignKey("orders.id", ondelete="SET NULL"),
                      nullable=True,
                    )
    customer_id   = Column(
                      UUID(as_uuid=True),
                      ForeignKey("customers.id", ondelete="SET NULL"),
                      nullable=True,
                    )

    # Ratings 1-5
    food_rating     = Column(Integer, nullable=True)
    service_rating  = Column(Integer, nullable=True)
    ambience_rating = Column(Integer, nullable=True)
    overall_rating  = Column(Integer, nullable=False)

    comment         = Column(Text,    nullable=True)
    is_public       = Column(Boolean, default=False, nullable=False)

    customer = relationship("Customer")