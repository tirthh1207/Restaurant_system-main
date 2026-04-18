# app/modules/customers/routes.py

from typing import List
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import (
    DbSession, AnyStaff, ManagerOrAbove, AdminOnly
)
from app.modules.customers.schemas import (
    CustomerCreate, CustomerUpdate,
    CustomerRead, CustomerWithLoyalty,
    LoyaltyAccountRead, LoyaltyTransactionRead,
    RedeemPointsRequest, ManualAdjustmentRequest,
    LeaderboardEntry,
)
from app.modules.customers.service import CustomerService
from app.modules.customers.loyalty import LoyaltyService
from app.modules.customers.repository import LoyaltyRepository

router = APIRouter(prefix="/customers", tags=["Customers"])


# ── Customers ─────────────────────────────────────────────────────────────────

@router.post(
    "",
    response_model=CustomerRead,
    status_code=status.HTTP_201_CREATED,
)
def create_customer(
    data: CustomerCreate,
    db:   DbSession,
    _:    AnyStaff,
):
    try:
        return CustomerService(db).create_customer(data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get("", response_model=List[CustomerRead])
def list_customers(
    db:    DbSession,
    _:     AnyStaff,
    skip:  int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    return CustomerService(db).get_all(skip=skip, limit=limit)


@router.get("/search", response_model=List[CustomerRead])
def search_customers(
    q:  str,
    db: DbSession,
    _:  AnyStaff,
):
    return CustomerService(db).search(q)


@router.get("/{customer_id}", response_model=CustomerWithLoyalty)
def get_customer(customer_id: UUID, db: DbSession, _: AnyStaff):
    try:
        return CustomerService(db).get_customer(customer_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.patch("/{customer_id}", response_model=CustomerRead)
def update_customer(
    customer_id: UUID,
    data:        CustomerUpdate,
    db:          DbSession,
    _:           AnyStaff,
):
    try:
        return CustomerService(db).update_customer(customer_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ── Loyalty ───────────────────────────────────────────────────────────────────

@router.get(
    "/{customer_id}/loyalty",
    response_model=LoyaltyAccountRead,
)
def get_loyalty_account(
    customer_id: UUID,
    db: DbSession,
    _:  AnyStaff,
):
    try:
        return LoyaltyService(db).get_account(customer_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "/{customer_id}/loyalty/redeem",
    response_model=LoyaltyAccountRead,
)
def redeem_points(
    customer_id: UUID,
    data:        RedeemPointsRequest,
    db:          DbSession,
    staff:       AnyStaff,
):
    """
    Redeem loyalty points against a billed order.
    Returns updated account with discount amount applied.
    """
    try:
        account, discount = LoyaltyService(db).redeem_points(
            customer_id=customer_id,
            points_to_redeem=data.points_to_redeem,
            order_id=data.order_id,
            order_total=data.order_total,
            recorded_by=staff.staff_id,
        )
        return account
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post(
    "/{customer_id}/loyalty/adjust",
    response_model=LoyaltyAccountRead,
)
def manual_adjustment(
    customer_id: UUID,
    data:        ManualAdjustmentRequest,
    db:          DbSession,
    staff:       ManagerOrAbove,
):
    """Admin-level manual points adjustment."""
    try:
        return LoyaltyService(db).manual_adjustment(
            customer_id=customer_id,
            points_delta=data.points_delta,
            note=data.note,
            recorded_by=staff.staff_id,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get(
    "/{customer_id}/loyalty/history",
    response_model=List[LoyaltyTransactionRead],
)
def loyalty_history(
    customer_id: UUID,
    db:    DbSession,
    _:     AnyStaff,
    skip:  int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    try:
        return LoyaltyService(db).get_transaction_history(
            customer_id, skip=skip, limit=limit
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/loyalty/leaderboard", response_model=List[LoyaltyAccountRead])
def leaderboard(
    db:    DbSession,
    _:     AnyStaff,
    limit: int = Query(default=20, ge=1, le=100),
):
    repo = LoyaltyRepository(db)
    return repo.get_leaderboard(limit=limit)