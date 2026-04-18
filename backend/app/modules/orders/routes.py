# app/modules/orders/routes.py

from uuid import UUID
from typing import List

from fastapi import APIRouter, HTTPException, status, Query

from app.core.dependencies import (
    DbSession, CashierOrAbove, AnyStaff, ManagerOrAbove
)
from app.modules.orders.schemas import (
    OrderCreate, OrderRead, OrderStatusUpdate,
    OrderItemAdd, DiscountApply, PaymentCreate
)
from app.modules.orders.service import OrderService
from app.modules.orders.state_machine import InvalidTransitionError

router = APIRouter(prefix="/orders", tags=["Orders"])


def _svc(db: DbSession) -> OrderService:
    return OrderService(db)


# ── Create Order ──────────────────────────────────────────────────────────────

@router.post("", response_model=OrderRead, status_code=status.HTTP_201_CREATED)
def create_order(
    data:  OrderCreate,
    db:    DbSession,
    staff: CashierOrAbove,
):
    try:
        return _svc(db).create_order(data, created_by=staff.staff_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ── Get Orders ────────────────────────────────────────────────────────────────

@router.get("", response_model=List[OrderRead])
def list_active_orders(
    db:    DbSession,
    _:     AnyStaff,
    skip:  int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    return _svc(db).get_active_orders(skip=skip, limit=limit)


@router.get("/{order_id}", response_model=OrderRead)
def get_order(order_id: UUID, db: DbSession, _: AnyStaff):
    try:
        return _svc(db).get_order(order_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── Item Management ───────────────────────────────────────────────────────────

@router.post("/{order_id}/items", response_model=OrderRead)
def add_item(
    order_id: UUID,
    data:     OrderItemAdd,
    db:       DbSession,
    _:        CashierOrAbove,
):
    try:
        return _svc(db).add_item(order_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/{order_id}/items/{item_id}", response_model=OrderRead)
def remove_item(
    order_id: UUID,
    item_id:  UUID,
    db:       DbSession,
    _:        CashierOrAbove,
):
    try:
        return _svc(db).remove_item(order_id, item_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ── Status Transition ─────────────────────────────────────────────────────────

@router.patch("/{order_id}/status", response_model=OrderRead)
def update_status(
    order_id: UUID,
    data:     OrderStatusUpdate,
    db:       DbSession,
    _:        AnyStaff,
):
    try:
        return _svc(db).transition_status(order_id, data.status)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ── Discount ──────────────────────────────────────────────────────────────────

@router.post("/{order_id}/discount", response_model=OrderRead)
def apply_discount(
    order_id: UUID,
    data:     DiscountApply,
    db:       DbSession,
    _:        ManagerOrAbove,
):
    try:
        return _svc(db).apply_discount(order_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ── Billing ───────────────────────────────────────────────────────────────────

@router.post("/{order_id}/bill", response_model=OrderRead)
def generate_bill(
    order_id: UUID,
    db:       DbSession,
    _:        CashierOrAbove,
):
    try:
        return _svc(db).generate_bill(order_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ── Payment ───────────────────────────────────────────────────────────────────

@router.post("/{order_id}/payments", response_model=OrderRead)
def record_payment(
    order_id: UUID,
    data:     PaymentCreate,
    db:       DbSession,
    _:        CashierOrAbove,
):
    try:
        return _svc(db).record_payment(order_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))