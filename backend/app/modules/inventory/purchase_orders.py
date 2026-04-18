# app/modules/inventory/purchase_orders.py

import uuid
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.constants import PurchaseOrderStatus
from app.modules.inventory.models import PurchaseOrder
from app.modules.inventory.repository import (
    PurchaseOrderRepository,
    IngredientRepository,
    StockLedgerRepository,
)
from app.modules.inventory.schemas import PurchaseOrderCreate, POReceipt


def _generate_po_number() -> str:
    return f"PO-{uuid.uuid4().hex[:8].upper()}"


class PurchaseOrderService:

    def __init__(self, db: Session):
        self.db              = db
        self.repo            = PurchaseOrderRepository(db)
        self.ingredient_repo = IngredientRepository(db)
        self.ledger_repo     = StockLedgerRepository(db)

    def create_po(
        self,
        data:       PurchaseOrderCreate,
        created_by: UUID,
    ) -> PurchaseOrder:
        """Create a draft purchase order."""

        # Validate all ingredients
        total = Decimal("0.00")
        for item in data.items:
            ingredient = self.ingredient_repo.get_by_id(item.ingredient_id)
            if not ingredient:
                raise ValueError(f"Ingredient {item.ingredient_id} not found")
            total += item.quantity_ordered * item.unit_cost

        po = self.repo.create(
            po_number=_generate_po_number(),
            supplier_id=data.supplier_id,
            status=PurchaseOrderStatus.DRAFT,
            total_amount=total,
            notes=data.notes,
            created_by=created_by,
        )

        for item_data in data.items:
            self.repo.add_item(
                purchase_order_id=po.id,
                ingredient_id=item_data.ingredient_id,
                quantity_ordered=item_data.quantity_ordered,
                unit_cost=item_data.unit_cost,
            )

        self.db.commit()
        self.db.refresh(po)
        return po

    def send_po(self, po_id: UUID) -> PurchaseOrder:
        """Mark PO as sent to supplier."""
        po = self._get_or_404(po_id)
        if po.status != PurchaseOrderStatus.DRAFT:
            raise ValueError(
                f"Only DRAFT purchase orders can be sent. Current: '{po.status}'"
            )
        po.status = PurchaseOrderStatus.SENT
        self.db.commit()
        self.db.refresh(po)
        return po

    def receive_po(
        self,
        po_id:       UUID,
        data:        POReceipt,
        received_by: UUID,
    ) -> PurchaseOrder:
        """
        Mark PO as received and add stock.

        For each item:
        - Record actual quantity received (may differ from ordered)
        - Write StockLedger entry
        - Update ingredient.current_stock

        This is the ONLY way stock is added from purchases.
        """
        po = self._get_or_404(po_id)

        if po.status != PurchaseOrderStatus.SENT:
            raise ValueError(
                f"Only SENT purchase orders can be received. Current: '{po.status}'"
            )

        # Map receipt items by PO item ID for quick lookup
        receipt_map = {
            str(r.purchase_order_item_id): r
            for r in data.items
        }

        for po_item in po.items:
            receipt = receipt_map.get(str(po_item.id))
            if not receipt:
                continue

            qty_received = receipt.quantity_received
            po_item.quantity_received = qty_received

            # Update ingredient stock
            self.ingredient_repo.update_stock(
                ingredient_id=po_item.ingredient_id,
                quantity_change=qty_received,
            )

            # Write ledger entry
            self.ledger_repo.create_entry(
                ingredient_id=po_item.ingredient_id,
                quantity_change=qty_received,
                entry_type="purchase",
                purchase_order_id=po.id,
                unit_cost=po_item.unit_cost,
                recorded_by=received_by,
                notes=data.notes,
            )

        po.status      = PurchaseOrderStatus.RECEIVED
        po.received_by = received_by

        self.db.commit()
        self.db.refresh(po)
        return po

    def get_po(self, po_id: UUID) -> PurchaseOrder:
        return self._get_or_404(po_id)

    def _get_or_404(self, po_id: UUID) -> PurchaseOrder:
        po = self.repo.get_by_id(po_id)
        if not po:
            raise ValueError(f"Purchase order {po_id} not found")
        return po