# app/modules/orders/service.py

import uuid
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.constants import (
    OrderStatus, PaymentStatus, DiscountType
)
from app.modules.orders.models import Order, OrderItem, Payment
from app.modules.orders.repository import OrderRepository
from app.modules.orders.state_machine import OrderStateMachine, InvalidTransitionError
from app.modules.orders.calculations import (
    calculate_bill, OrderItemInput
)
from app.modules.orders.schemas import (
    OrderCreate, OrderItemAdd,
    DiscountApply, PaymentCreate
)
from app.modules.menu.repository import MenuItemRepository
from app.core.constants import MenuItemStatus


def _generate_order_number() -> str:
    """
    Generates a short, human-readable order number.
    Format: ORD-XXXXXXXX (8 hex chars)
    In production consider a sequence-based approach per outlet.
    """
    return f"ORD-{uuid.uuid4().hex[:8].upper()}"


class OrderService:

    def __init__(self, db: Session):
        self.db       = db
        self.repo     = OrderRepository(db)
        self.menu_repo = MenuItemRepository(db)

    # ── Create ────────────────────────────────────────────────────────────────

    def create_order(
        self,
        data:       OrderCreate,
        created_by: UUID,
    ) -> Order:
        order = self.repo.create(
            order_number=_generate_order_number(),
            order_type=data.order_type,
            status=OrderStatus.DRAFT,
            table_number=data.table_number,
            customer_id=data.customer_id,
            notes=data.notes,
            created_by=created_by,
        )

        for item_data in data.items:
            self._attach_item(order, item_data)

        self.db.commit()
        self.db.refresh(order)
        return order

    # ── Item Management ───────────────────────────────────────────────────────

    def add_item(self, order_id: UUID, data: OrderItemAdd) -> Order:
        order = self._get_or_404(order_id)
        OrderStateMachine(order.status).assert_modifiable()
        self._attach_item(order, data)
        self.db.commit()
        self.db.refresh(order)
        return order

    def remove_item(self, order_id: UUID, item_id: UUID) -> Order:
        order = self._get_or_404(order_id)
        OrderStateMachine(order.status).assert_modifiable()

        item = self.repo.get_item(item_id)
        if not item or item.order_id != order_id:
            raise ValueError("Item not found in this order")

        if len(order.items) <= 1:
            raise ValueError(
                "Cannot remove the last item. Cancel the order instead."
            )

        self.repo.remove_item(item)
        self.db.commit()
        self.db.refresh(order)
        return order

    # ── State Transitions ─────────────────────────────────────────────────────

    def transition_status(self, order_id: UUID, new_status: str) -> Order:
        order = self._get_or_404(order_id)

        try:
            OrderStateMachine(order.status).transition_to(new_status)
        except InvalidTransitionError as e:
            raise ValueError(str(e))

        order.status = new_status
        self.db.commit()
        self.db.refresh(order)
        return order

    # ── Billing ───────────────────────────────────────────────────────────────

    def apply_discount(self, order_id: UUID, data: DiscountApply) -> Order:
        order = self._get_or_404(order_id)

        if order.status not in {OrderStatus.DRAFT,
                                 OrderStatus.CONFIRMED,
                                 OrderStatus.SERVED}:
            raise ValueError(
                "Discounts can only be applied to DRAFT, CONFIRMED, or SERVED orders"
            )

        order.discount_type   = data.discount_type
        order.discount_value  = data.discount_value
        order.discount_reason = data.reason
        self.db.commit()
        self.db.refresh(order)
        return order

    def generate_bill(self, order_id: UUID) -> Order:
        """
        Calculates and freezes the bill onto the Order record.
        Transitions order to BILLED.
        Only callable from SERVED state.
        """
        order = self._get_or_404(order_id)

        try:
            OrderStateMachine(order.status).transition_to(OrderStatus.BILLED)
        except InvalidTransitionError as e:
            raise ValueError(str(e))

        if not order.items:
            raise ValueError("Cannot bill an order with no items")

        inputs = [
            OrderItemInput(
                unit_price=item.unit_price,
                quantity=item.quantity,
                gst_percentage=item.gst_percentage,
            )
            for item in order.items
        ]

        bill = calculate_bill(
            items=inputs,
            discount_type=order.discount_type,
            discount_value=order.discount_value,
        )

        # Freeze bill snapshot onto the order — immutable after this point
        order.subtotal    = bill.subtotal
        order.discount    = bill.discount
        order.gst_amount  = bill.gst_amount
        order.round_off   = bill.round_off
        order.grand_total = bill.grand_total
        order.status      = OrderStatus.BILLED

        self.db.commit()
        self.db.refresh(order)
        return order

    # ── Payment ───────────────────────────────────────────────────────────────

    def record_payment(self, order_id: UUID, data: PaymentCreate) -> Order:
        order = self._get_or_404(order_id)

        if order.status != OrderStatus.BILLED:
            raise ValueError("Payment can only be recorded for BILLED orders")

        # Validate payment amount doesn't exceed what's owed
        already_paid = sum(
            p.amount for p in order.payments
            if p.status == PaymentStatus.SUCCESS
        )
        remaining = order.grand_total - already_paid

        if data.amount > remaining:
            raise ValueError(
                f"Payment amount ₹{data.amount} exceeds "
                f"remaining balance ₹{remaining}"
            )

        self.repo.add_payment(
            order_id=order_id,
            method=data.method,
            status=PaymentStatus.SUCCESS,
            amount=data.amount,
            transaction_id=data.transaction_id,
        )

        # If fully paid, transition to PAID
        new_paid_total = already_paid + data.amount
        if new_paid_total >= order.grand_total:
            order.status = OrderStatus.PAID

        self.db.commit()
        self.db.refresh(order)
        return order

    # ── Queries ───────────────────────────────────────────────────────────────

    def get_order(self, order_id: UUID) -> Order:
        return self._get_or_404(order_id)

    def get_active_orders(self, skip: int = 0, limit: int = 50) -> List[Order]:
        return self.repo.get_active_orders(skip=skip, limit=limit)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _get_or_404(self, order_id: UUID) -> Order:
        order = self.repo.get_by_id(order_id)
        if not order:
            raise ValueError(f"Order {order_id} not found")
        return order

    def _attach_item(self, order: Order, data: OrderItemAdd) -> OrderItem:
        """
        Validates menu item existence and availability,
        then attaches it to the order with a price snapshot.
        """
        menu_item = self.menu_repo.get_by_id(data.menu_item_id)

        if not menu_item:
            raise ValueError(f"Menu item {data.menu_item_id} does not exist")
        if menu_item.status != MenuItemStatus.ACTIVE:
            raise ValueError(f"Menu item '{menu_item.name}' is not available")

        return self.repo.add_item(
            order_id=order.id,
            menu_item_id=menu_item.id,
            name=menu_item.name,               # snapshot
            unit_price=menu_item.price,         # snapshot
            gst_percentage=menu_item.gst_percentage,  # snapshot
            quantity=data.quantity,
            notes=data.notes,
        )