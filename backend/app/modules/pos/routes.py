# app/modules/pos/routes.py

from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import (
    DbSession, CashierOrAbove, ManagerOrAbove
)
from app.modules.pos.schemas import (
    POSSessionOpen, POSSessionClose, POSSessionRead,
    QuickOrderRequest, SplitPaymentRequest,
    QuickOrderResponse,
)
from app.modules.pos.service import POSService
from app.modules.orders.schemas import OrderRead

router = APIRouter(prefix="/pos", tags=["POS"])


def _svc(db: DbSession) -> POSService:
    return POSService(db)


# ── Session ───────────────────────────────────────────────────────────────────

@router.post(
    "/sessions",
    response_model=POSSessionRead,
    status_code=status.HTTP_201_CREATED,
)
def open_session(
    data:  POSSessionOpen,
    db:    DbSession,
    staff: CashierOrAbove,
):
    """Open a new POS session for a terminal."""
    try:
        return _svc(db).open_session(data, opened_by=staff.staff_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.post("/sessions/{session_id}/close", response_model=POSSessionRead)
def close_session(
    session_id: UUID,
    data:       POSSessionClose,
    db:         DbSession,
    staff:      ManagerOrAbove,
):
    """
    Close a POS session and compute shift summary.
    Requires manager or above — cashiers cannot close their own session.
    """
    try:
        return _svc(db).close_session(
            session_id, data, closed_by=staff.staff_id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/sessions/{session_id}", response_model=POSSessionRead)
def get_session(
    session_id: UUID,
    db:         DbSession,
    _:          CashierOrAbove,
):
    """Get a specific POS session."""
    try:
        return _svc(db).get_session(session_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── Quick Order ───────────────────────────────────────────────────────────────

@router.post("/quick-order", response_model=OrderRead)
def quick_order(
    data:  QuickOrderRequest,
    db:    DbSession,
    staff: CashierOrAbove,
):
    """
    Counter fast path — create, confirm, KOT, and bill in one call.
    Returns a BILLED order ready for payment.
    Only for TAKEAWAY and DELIVERY order types.
    """
    try:
        return _svc(db).quick_order(data, staff_id=staff.staff_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ── Split Payment ─────────────────────────────────────────────────────────────

@router.post("/orders/{order_id}/split-payment", response_model=OrderRead)
def split_payment(
    order_id: UUID,
    data:     SplitPaymentRequest,
    db:       DbSession,
    _:        CashierOrAbove,
):
    """
    Accept multiple payment methods for a single billed order.
    Total of all payments must exactly equal grand_total.
    """
    try:
        return _svc(db).record_split_payment(order_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))