# app/modules/menu/routes.py

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, HTTPException, status, Query
from sqlalchemy.orm import Session

from app.core.dependencies import (
    DbSession, ManagerOrAbove, AnyStaff
)
from app.modules.menu.schemas import (
    CategoryCreate, CategoryRead,
    MenuItemCreate, MenuItemUpdate, MenuItemRead,
)
from app.modules.menu.service import CategoryService, MenuItemService

router = APIRouter(prefix="/menu", tags=["Menu"])


# ── Categories ────────────────────────────────────────────────────────────────

@router.post(
    "/categories",
    response_model=CategoryRead,
    status_code=status.HTTP_201_CREATED,
)
def create_category(
    data: CategoryCreate,
    db:   DbSession,
    _:    ManagerOrAbove,
):
    try:
        return CategoryService(db).create_category(data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get("/categories", response_model=List[CategoryRead])
def list_categories(
    db:   DbSession,
    _:    AnyStaff,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    return CategoryService(db).get_all(skip=skip, limit=limit)


# ── Menu Items ────────────────────────────────────────────────────────────────

@router.post(
    "/items",
    response_model=MenuItemRead,
    status_code=status.HTTP_201_CREATED,
)
def create_item(
    data: MenuItemCreate,
    db:   DbSession,
    _:    ManagerOrAbove,
):
    try:
        return MenuItemService(db).create_item(data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/items", response_model=List[MenuItemRead])
def list_items(
    db:          DbSession,
    _:           AnyStaff,
    category_id: Optional[UUID] = None,
    skip:        int = Query(default=0, ge=0),
    limit:       int = Query(default=20, ge=1, le=100),
):
    return MenuItemService(db).get_items(
        skip=skip, limit=limit, category_id=category_id
    )


@router.get("/items/{item_id}", response_model=MenuItemRead)
def get_item(item_id: UUID, db: DbSession, _: AnyStaff):
    item = MenuItemService(db).get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.patch("/items/{item_id}", response_model=MenuItemRead)
def update_item(
    item_id: UUID,
    data:    MenuItemUpdate,
    db:      DbSession,
    _:       ManagerOrAbove,
):
    try:
        return MenuItemService(db).update_item(item_id, data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(item_id: UUID, db: DbSession, _: ManagerOrAbove):
    try:
        MenuItemService(db).delete_item(item_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))