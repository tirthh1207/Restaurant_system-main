# app/modules/kitchen/schemas.py

from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict


# ── KOT Item ──────────────────────────────────────────────────────────────────

class KOTItemRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:            UUID
    order_item_id: UUID
    name:          str
    quantity:      int
    notes:         Optional[str]
    is_ready:      bool


# ── KOT ───────────────────────────────────────────────────────────────────────

class KOTRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:           UUID
    order_id:     UUID
    kot_number:   str
    order_number: str
    table_number: Optional[str]
    status:       str
    station:      Optional[str]
    notes:        Optional[str]
    items:        List[KOTItemRead] = []


class KOTItemReadyUpdate(BaseModel):
    """Mark specific items as ready on a KOT."""
    item_ids: List[UUID]


class KOTStatusUpdate(BaseModel):
    """Kitchen accepts or cancels a KOT."""
    status: str  # accepted | cancelled