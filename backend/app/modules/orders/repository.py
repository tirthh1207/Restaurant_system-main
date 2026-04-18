# app/modules/orders/repository.py

from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.modules.orders.models import Order, OrderItem, Payment
from app.core.constants import OrderStatus


class OrderRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, order_id: UUID) -> Optional[Order]:
        return (
            self.db.query(Order)
            .options(
                joinedload(Order.items),
                joinedload(Order.payments),
            )
            .filter(Order.id == order_id)
            .first()
        )

    def get_by_order_number(self, order_number: str) -> Optional[Order]:
        return (
            self.db.query(Order)
            .filter(Order.order_number == order_number)
            .first()
        )

    def get_active_orders(self, skip: int = 0, limit: int = 50) -> List[Order]:
        terminal = [OrderStatus.PAID, OrderStatus.CANCELLED]
        return (
            self.db.query(Order)
            .options(joinedload(Order.items))
            .filter(Order.status.notin_(terminal))
            .order_by(Order.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def create(self, **kwargs) -> Order:
        order = Order(**kwargs)
        self.db.add(order)
        self.db.flush()
        return order

    def add_item(self, order_id: UUID, **kwargs) -> OrderItem:
        item = OrderItem(order_id=order_id, **kwargs)
        self.db.add(item)
        self.db.flush()
        return item

    def get_item(self, item_id: UUID) -> Optional[OrderItem]:
        return self.db.query(OrderItem).filter(OrderItem.id == item_id).first()

    def remove_item(self, item: OrderItem) -> None:
        self.db.delete(item)
        self.db.flush()

    def add_payment(self, **kwargs) -> Payment:
        payment = Payment(**kwargs)
        self.db.add(payment)
        self.db.flush()
        return payment