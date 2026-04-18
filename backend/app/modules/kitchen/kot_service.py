# app/modules/kitchen/kot_service.py

import uuid
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.constants import KOTStatus, OrderStatus
from app.modules.kitchen.models import KOT, KOTItem
from app.modules.kitchen.repository import KOTRepository
from app.modules.orders.repository import OrderRepository
from app.modules.orders.state_machine import OrderStateMachine, InvalidTransitionError


def _generate_kot_number(order_number: str, kot_index: int) -> str:
    """
    KOT number is human-readable and tied to order.
    e.g. ORD-AB12CD34-KOT-1, ORD-AB12CD34-KOT-2
    """
    return f"{order_number}-KOT-{kot_index}"


class KOTService:

    def __init__(self, db: Session):
        self.db        = db
        self.repo      = KOTRepository(db)
        self.order_repo = OrderRepository(db)

    def generate_kot(self, order_id: UUID) -> KOT:
        """
        Generates a KOT for all order items not yet sent to kitchen.

        Rules:
        - Order must be in CONFIRMED state to generate first KOT
        - Subsequent KOTs allowed if order is CONFIRMED or PREPARING
        - Only items with kot_sent=False are included
        - Marks included order items as kot_sent=True
        - Transitions order to PREPARING after first KOT

        Raises:
            ValueError: if order not found, wrong state, or no unsent items
        """
        order = self.order_repo.get_by_id(order_id)
        if not order:
            raise ValueError(f"Order {order_id} not found")

        allowed_states = {OrderStatus.CONFIRMED, OrderStatus.PREPARING}
        if order.status not in allowed_states:
            raise ValueError(
                f"KOT can only be generated for CONFIRMED or PREPARING orders. "
                f"Current status: '{order.status}'"
            )

        # Only items not yet sent to kitchen
        unsent_items = [i for i in order.items if not i.kot_sent]
        if not unsent_items:
            raise ValueError(
                "All items in this order have already been sent to kitchen"
            )

        # Determine KOT sequence number for this order
        existing_kots = self.repo.get_by_order_id(order_id)
        kot_index     = len(existing_kots) + 1

        kot = self.repo.create_kot(
            order_id=order_id,
            kot_number=_generate_kot_number(order.order_number, kot_index),
            order_number=order.order_number,
            table_number=order.table_number,
            status=KOTStatus.PENDING,
        )

        for order_item in unsent_items:
            self.repo.add_kot_item(
                kot_id=kot.id,
                order_item_id=order_item.id,
                name=order_item.name,
                quantity=order_item.quantity,
                notes=order_item.notes,
            )
            # Mark order item as sent — prevents duplicate KOTs
            order_item.kot_sent = True

        # Transition order to PREPARING on first KOT generation
        if order.status == OrderStatus.CONFIRMED:
            try:
                OrderStateMachine(order.status).transition_to(OrderStatus.PREPARING)
                order.status = OrderStatus.PREPARING
            except InvalidTransitionError as e:
                raise ValueError(str(e))

        self.db.commit()
        self.db.refresh(kot)
        return kot

    def get_kots_for_order(self, order_id: UUID) -> List[KOT]:
        order = self.order_repo.get_by_id(order_id)
        if not order:
            raise ValueError(f"Order {order_id} not found")
        return self.repo.get_by_order_id(order_id)

    def get_kot(self, kot_id: UUID) -> KOT:
        kot = self.repo.get_by_id(kot_id)
        if not kot:
            raise ValueError(f"KOT {kot_id} not found")
        return kot