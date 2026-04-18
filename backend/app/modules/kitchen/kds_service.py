# app/modules/kitchen/kds_service.py

from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.constants import KOTStatus, OrderStatus
from app.modules.kitchen.models import KOT
from app.modules.kitchen.repository import KOTRepository
from app.modules.orders.repository import OrderRepository


# Valid KDS-driven transitions
_KDS_TRANSITIONS: dict[str, set[str]] = {
    KOTStatus.PENDING:   {KOTStatus.ACCEPTED, KOTStatus.CANCELLED},
    KOTStatus.ACCEPTED:  {KOTStatus.PREPARING},
    KOTStatus.PREPARING: {KOTStatus.READY, KOTStatus.CANCELLED},
    KOTStatus.READY:     set(),       # terminal
    KOTStatus.CANCELLED: set(),       # terminal
}


class KDSService:

    def __init__(self, db: Session):
        self.db         = db
        self.repo       = KOTRepository(db)
        self.order_repo = OrderRepository(db)

    def get_active_kots(
        self,
        station: Optional[str] = None,
        skip:    int = 0,
        limit:   int = 50,
    ) -> List[KOT]:
        """
        Returns all KOTs currently visible on the KDS screen.
        Excludes READY and CANCELLED (terminal) KOTs.
        Optionally filtered by kitchen station.
        """
        return self.repo.get_active_kots(
            station=station, skip=skip, limit=limit
        )

    def update_kot_status(self, kot_id: UUID, new_status: str) -> KOT:
        """
        Kitchen staff updates KOT status via KDS.
        Validates transition before applying.
        """
        kot = self._get_or_404(kot_id)

        allowed = _KDS_TRANSITIONS.get(kot.status, set())
        if new_status not in allowed:
            raise ValueError(
                f"Cannot transition KOT from '{kot.status}' to '{new_status}'. "
                f"Allowed: {allowed or 'none (terminal)'}"
            )

        kot.status = new_status

        # When KOT is marked READY, check if all KOTs for the order are ready
        # If yes, auto-transition the order to READY
        if new_status == KOTStatus.READY:
            self._try_complete_order(kot.order_id)

        self.db.commit()
        self.db.refresh(kot)
        return kot

    def mark_items_ready(self, kot_id: UUID, item_ids: list[UUID]) -> KOT:
        """
        Mark specific KOT items as ready.
        When all items on a KOT are ready, auto-transition KOT to READY.
        """
        kot = self._get_or_404(kot_id)

        if kot.status not in {KOTStatus.ACCEPTED, KOTStatus.PREPARING}:
            raise ValueError(
                f"Items can only be marked ready on ACCEPTED or PREPARING KOTs. "
                f"Current status: '{kot.status}'"
            )

        # Validate all provided item IDs belong to this KOT
        kot_item_ids = {item.id for item in kot.items}
        invalid_ids  = set(item_ids) - kot_item_ids
        if invalid_ids:
            raise ValueError(
                f"Item IDs not found on this KOT: {invalid_ids}"
            )

        for item in kot.items:
            if item.id in set(item_ids):
                item.is_ready = True

        # Auto-complete KOT if all items are now ready
        if all(item.is_ready for item in kot.items):
            kot.status = KOTStatus.READY
            self._try_complete_order(kot.order_id)

        self.db.commit()
        self.db.refresh(kot)
        return kot

    # ── Internal ──────────────────────────────────────────────────────────────

    def _get_or_404(self, kot_id: UUID) -> KOT:
        kot = self.repo.get_by_id(kot_id)
        if not kot:
            raise ValueError(f"KOT {kot_id} not found")
        return kot

    def _try_complete_order(self, order_id: UUID) -> None:
        """
        If all non-cancelled KOTs for an order are READY,
        auto-transition the order status to READY.
        This is the kitchen module's only write-back to the orders table.
        """
        if not self.repo.all_kots_ready(order_id):
            return

        order = self.order_repo.get_by_id(order_id)
        if not order:
            return

        # Only transition if currently PREPARING
        if order.status == OrderStatus.PREPARING:
            order.status = OrderStatus.READY