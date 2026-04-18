# app/modules/finance/routes.py

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import (
    DbSession, ManagerOrAbove, CashierOrAbove, AnyStaff
)
from app.modules.finance.schemas import (
    InvoiceRequest, InvoiceRead,
    ExpenseCreate, ExpenseRead, ExpenseFilter,
    PLRequest, PLResponse,
)
from app.modules.finance.invoices import InvoiceService
from app.modules.finance.expenses import ExpenseService
from app.modules.finance.profit_loss import ProfitLossService

router = APIRouter(prefix="/finance", tags=["Finance"])


# ── Invoices ──────────────────────────────────────────────────────────────────

@router.post(
    "/invoices",
    response_model=InvoiceRead,
    status_code=status.HTTP_201_CREATED,
)
def generate_invoice(
    data: InvoiceRequest,
    db:   DbSession,
    _:    CashierOrAbove,
):
    """Generate a GST invoice for a paid order."""
    try:
        return InvoiceService(db).generate_invoice(
            order_id=data.order_id,
            buyer_name=data.buyer_name,
            buyer_gstin=data.buyer_gstin,
            buyer_phone=data.buyer_phone,
            buyer_address=data.buyer_address,
            is_interstate=data.is_interstate,
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/invoices/{invoice_id}", response_model=InvoiceRead)
def get_invoice(invoice_id: UUID, db: DbSession, _: AnyStaff):
    try:
        return InvoiceService(db).get_invoice(invoice_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.get("/invoices/by-order/{order_id}", response_model=InvoiceRead)
def get_invoice_by_order(order_id: UUID, db: DbSession, _: AnyStaff):
    try:
        return InvoiceService(db).get_invoice_by_order(order_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── Expenses ──────────────────────────────────────────────────────────────────

@router.post(
    "/expenses",
    response_model=ExpenseRead,
    status_code=status.HTTP_201_CREATED,
)
def record_expense(
    data:  ExpenseCreate,
    db:    DbSession,
    staff: ManagerOrAbove,
):
    try:
        return ExpenseService(db).record_expense(data, recorded_by=staff.staff_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/expenses", response_model=List[ExpenseRead])
def list_expenses(
    db:        DbSession,
    _:         ManagerOrAbove,
    category:  Optional[str] = Query(default=None),
    date_from: Optional[str] = Query(default=None),
    date_to:   Optional[str] = Query(default=None),
    skip:      int           = Query(default=0, ge=0),
    limit:     int           = Query(default=50, ge=1, le=200),
):
    return ExpenseService(db).get_expenses(
        ExpenseFilter(
            category=category,
            date_from=date_from,
            date_to=date_to,
            skip=skip,
            limit=limit,
        )
    )


# ── P&L ───────────────────────────────────────────────────────────────────────

@router.post("/profit-loss", response_model=PLResponse)
def profit_loss(
    data: PLRequest,
    db:   DbSession,
    _:    ManagerOrAbove,
):
    """
    Compute P&L for a date range.
    Expensive query — consider caching for large datasets.
    """
    if data.date_from > data.date_to:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="date_from must be before date_to",
        )
    result = ProfitLossService(db).compute(data.date_from, data.date_to)
    return PLResponse(**result.__dict__)