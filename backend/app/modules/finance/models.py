# app/modules/inventory/routes.py

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import (
    DbSession, AnyStaff, ManagerOrAbove
)
from app.modules.inventory.schemas import (
    IngredientCreate, IngredientUpdate, IngredientRead,
    StockAdjustment, StockLedgerRead,
    RecipeCreate, RecipeRead,
    PurchaseOrderCreate, PurchaseOrderRead, POReceipt,
    SupplierCreate, SupplierRead,
)
from app.modules.inventory.service import IngredientService
from app.modules.inventory.recipe import RecipeService
from app.modules.inventory.purchase_orders import PurchaseOrderService

router = APIRouter(prefix="/inventory", tags=["Inventory"])


# ── Ingredients ───────────────────────────────────────────────────────────────

@router.post(
    "/ingredients",
    response_model=IngredientRead,
    status_code=status.HTTP_201_CREATED,
)
def create_ingredient(
    data:  IngredientCreate,
    db:    DbSession,
    staff: ManagerOrAbove,
):
    try:
        return IngredientService(db).create_ingredient(data, recorded_by=staff.staff_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/ingredients", response_model=List[IngredientRead])
def list_ingredients(
    db:            DbSession,
    _:             AnyStaff,
    below_reorder: bool = Query(default=False),
    skip:          int  = Query(default=0, ge=0),
    limit:         int  = Query(default=50, ge=1, le=200),
):
    return IngredientService(db).get_all(
        skip=skip, limit=limit, below_reorder=below_reorder
    )


@router.patch("/ingredients/{ingredient_id}", response_model=IngredientRead)
def update_ingredient(
    ingredient_id: UUID,
    data:          IngredientUpdate,
    db:            DbSession,
    _:             ManagerOrAbove,
):
    try:
        return IngredientService(db).update_ingredient(ingredient_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/ingredients/adjust", response_model=IngredientRead)
def adjust_stock(
    data:  StockAdjustment,
    db:    DbSession,
    staff: ManagerOrAbove,
):
    try:
        return IngredientService(db).adjust_stock(data, recorded_by=staff.staff_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get(
    "/ingredients/{ingredient_id}/history",
    response_model=List[StockLedgerRead],
)
def stock_history(
    ingredient_id: UUID,
    db:    DbSession,
    _:     ManagerOrAbove,
    skip:  int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
):
    try:
        return IngredientService(db).get_stock_history(
            ingredient_id, skip=skip, limit=limit
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── Recipes ───────────────────────────────────────────────────────────────────

@router.post(
    "/recipes",
    response_model=RecipeRead,
    status_code=status.HTTP_201_CREATED,
)
def create_recipe(
    data: RecipeCreate,
    db:   DbSession,
    _:    ManagerOrAbove,
):
    try:
        return RecipeService(db).create_recipe(data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/recipes/{menu_item_id}", response_model=RecipeRead)
def get_recipe(
    menu_item_id: UUID,
    db: DbSession,
    _:  AnyStaff,
):
    try:
        return RecipeService(db).get_recipe(menu_item_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


# ── Purchase Orders ───────────────────────────────────────────────────────────

@router.post(
    "/purchase-orders",
    response_model=PurchaseOrderRead,
    status_code=status.HTTP_201_CREATED,
)
def create_po(
    data:  PurchaseOrderCreate,
    db:    DbSession,
    staff: ManagerOrAbove,
):
    try:
        return PurchaseOrderService(db).create_po(data, created_by=staff.staff_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/purchase-orders/{po_id}/send", response_model=PurchaseOrderRead)
def send_po(po_id: UUID, db: DbSession, _: ManagerOrAbove):
    try:
        return PurchaseOrderService(db).send_po(po_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post("/purchase-orders/{po_id}/receive", response_model=PurchaseOrderRead)
def receive_po(
    po_id: UUID,
    data:  POReceipt,
    db:    DbSession,
    staff: ManagerOrAbove,
):
    try:
        return PurchaseOrderService(db).receive_po(
            po_id, data, received_by=staff.staff_id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/purchase-orders", response_model=List[PurchaseOrderRead])
def list_pos(
    db:     DbSession,
    _:      ManagerOrAbove,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    skip:   int = Query(default=0, ge=0),
    limit:  int = Query(default=20, ge=1, le=100),
):
    return PurchaseOrderService(db).repo.get_all(
        status=status_filter, skip=skip, limit=limit
    )