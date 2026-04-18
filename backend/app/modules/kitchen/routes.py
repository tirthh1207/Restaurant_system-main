# app/modules/kitchen/routes.py

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import DbSession, AnyStaff, CashierOrAbove
from app.modules.kitchen.schemas import (
    KOTRead, KOTStatusUpdate, KOTItemReadyUpdate
)
from app.modules.kitchen.kot_service import KOTService
from app.modules.kitchen.kds_service import KDSService

router = APIRouter(tags=["Kitchen"])


# ── KOT Generation ────────────────────────────────────────────────────────────

@router.post(
    "/orders/{order_id}/kot",
    response_model=KOTRead,
    status_code=status.HTTP_201_CREATED,
)
def generate_kot(
    order_id: UUID,
    db:       DbSession,
    _:        CashierOrAbove,
):
    """
    Generate a KOT for all unsent items on a confirmed order.
    Marks those items as sent and transitions order to PREPARING.
    """
    try:
        return KOTService(db).generate_kot(order_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/orders/{order_id}/kots", response_model=List[KOTRead])
def get_kots_for_order(
    order_id: UUID,
    db:       DbSession,
    _:        AnyStaff,
):
    """Get all KOTs generated for a specific order."""
    try:
        return KOTService(db).get_kots_for_order(order_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── KDS — Kitchen Display ─────────────────────────────────────────────────────

@router.get("/kds", response_model=List[KOTRead])
def get_kds_display(
    db:      DbSession,
    _:       AnyStaff,
    station: Optional[str] = Query(default=None),
    skip:    int           = Query(default=0, ge=0),
    limit:   int           = Query(default=20, ge=1, le=100),
):
    """
    KDS screen feed — returns all active KOTs.
    Kitchen staff poll or subscribe to this endpoint.
    Optionally filter by station (grill, beverages, etc.)
    """
    return KDSService(db).get_active_kots(
        station=station, skip=skip, limit=limit
    )


@router.patch("/kots/{kot_id}/status", response_model=KOTRead)
def update_kot_status(
    kot_id: UUID,
    data:   KOTStatusUpdate,
    db:     DbSession,
    _:      AnyStaff,
):
    """
    Kitchen updates KOT status: PENDING → ACCEPTED → PREPARING → READY.
    Automatically transitions order to READY when all KOTs are complete.
    """
    try:
        return KDSService(db).update_kot_status(kot_id, data.status)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch("/kots/{kot_id}/items/ready", response_model=KOTRead)
def mark_items_ready(
    kot_id: UUID,
    data:   KOTItemReadyUpdate,
    db:     DbSession,
    _:      AnyStaff,
):
    """
    Mark specific items as ready on a KOT.
    When all items are ready, KOT auto-transitions to READY.
    """
    try:
        return KDSService(db).mark_items_ready(kot_id, data.item_ids)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))