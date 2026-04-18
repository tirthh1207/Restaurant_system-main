# app/modules/orders/models.py

from decimal import Decimal
from sqlalchemy import (
    Column, String, Integer, Numeric,
    ForeignKey, Text, Boolean
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.core.database import Base
from app.core.constants import (
    OrderStatus, OrderType,
    PaymentMethod, PaymentStatus
)


class Order(Base):
    __tablename__ = "orders"

    # ── Identity ──────────────────────────────────────────────────────────────
    order_number = Column(String(20), unique=True, nullable=False, index=True)
    order_type   = Column(String(20), nullable=False)               # OrderType
    status       = Column(String(20), nullable=False,
                          default=OrderStatus.DRAFT)

    # ── Table / Delivery info ─────────────────────────────────────────────────
    table_number      = Column(String(20), nullable=True)           # dine-in
    customer_id       = Column(UUID(as_uuid=True),
                               ForeignKey("customers.id",
                                          ondelete="SET NULL"),
                               nullable=True)
    delivery_address  = Column(Text, nullable=True)                 # delivery
    aggregator_platform = Column(String(20), nullable=True)         # swiggy/zomato
    aggregator_order_id = Column(String(100), nullable=True)

    # ── Staff ─────────────────────────────────────────────────────────────────
    created_by = Column(UUID(as_uuid=True),
                        ForeignKey("staff.id", ondelete="SET NULL"),
                        nullable=True)

    # ── Bill Snapshot (populated at billing time) ─────────────────────────────
    # These are intentionally denormalized — billing snapshot must be immutable
    subtotal    = Column(Numeric(10, 2), nullable=True)
    discount    = Column(Numeric(10, 2), nullable=True, default=Decimal("0.00"))
    gst_amount  = Column(Numeric(10, 2), nullable=True)
    round_off   = Column(Numeric(4,  2), nullable=True, default=Decimal("0.00"))
    grand_total = Column(Numeric(10, 2), nullable=True)

    # ── Discount metadata ─────────────────────────────────────────────────────
    discount_type   = Column(String(20), nullable=True)  # flat | percentage
    discount_value  = Column(Numeric(10, 2), nullable=True)
    discount_reason = Column(String(200), nullable=True)

    # ── Notes ─────────────────────────────────────────────────────────────────
    notes = Column(Text, nullable=True)

    # ── Relationships ─────────────────────────────────────────────────────────
    items    = relationship("OrderItem", back_populates="order",
                            cascade="all, delete-orphan")
    payments = relationship("Payment",  back_populates="order",
                            cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    order_id    = Column(UUID(as_uuid=True),
                         ForeignKey("orders.id", ondelete="CASCADE"),
                         nullable=False, index=True)
    menu_item_id = Column(UUID(as_uuid=True),
                          ForeignKey("menu_items.id", ondelete="RESTRICT"),
                          nullable=False)

    name        = Column(String(200), nullable=False)  # snapshot at order time
    unit_price  = Column(Numeric(10, 2), nullable=False)  # snapshot at order time
    quantity    = Column(Integer, nullable=False, default=1)
    notes       = Column(String(300), nullable=True)     # e.g. "no onion"

    # GST rate snapshot for this item at order time
    gst_percentage = Column(Numeric(5, 2), nullable=False, default=Decimal("5.00"))

    kot_sent    = Column(Boolean, default=False, nullable=False)

    order       = relationship("Order", back_populates="items")

    @property
    def line_total(self) -> Decimal:
        """Pre-tax line total for this item."""
        return self.unit_price * self.quantity


class Payment(Base):
    __tablename__ = "payments"

    order_id       = Column(UUID(as_uuid=True),
                            ForeignKey("orders.id", ondelete="CASCADE"),
                            nullable=False, index=True)
    method         = Column(String(20), nullable=False)   # PaymentMethod
    status         = Column(String(20), nullable=False,
                            default=PaymentStatus.PENDING)
    amount         = Column(Numeric(10, 2), nullable=False)

    # External references
    transaction_id  = Column(String(200), nullable=True)  # UPI/card txn ID
    gateway_payload = Column(Text, nullable=True)          # raw gateway response

    order = relationship("Order", back_populates="payments")