# app/modules/kitchen/repository.py

from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.modules.kitchen.models import KOT, KOTItem
from app.core.constants import KOTStatus


class KOTRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, kot_id: UUID) -> Optional[KOT]:
        return (
            self.db.query(KOT)
            .options(joinedload(KOT.items))
            .filter(KOT.id == kot_id)
            .first()
        )

    def get_by_order_id(self, order_id: UUID) -> List[KOT]:
        return (
            self.db.query(KOT)
            .options(joinedload(KOT.items))
            .filter(KOT.order_id == order_id)
            .order_by(KOT.created_at.asc())
            .all()
        )

    def get_active_kots(
        self,
        station: Optional[str] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[KOT]:
        """
        Returns KOTs visible on KDS — everything except terminal states.
        """
        terminal = [KOTStatus.READY, KOTStatus.CANCELLED]
        q = (
            self.db.query(KOT)
            .options(joinedload(KOT.items))
            .filter(KOT.status.notin_(terminal))
        )
        if station:
            q = q.filter(KOT.station == station)

        return (
            q.order_by(KOT.created_at.asc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def get_kot_item(self, item_id: UUID) -> Optional[KOTItem]:
        return self.db.query(KOTItem).filter(KOTItem.id == item_id).first()

    def create_kot(self, **kwargs) -> KOT:
        kot = KOT(**kwargs)
        self.db.add(kot)
        self.db.flush()
        return kot

    def add_kot_item(self, **kwargs) -> KOTItem:
        item = KOTItem(**kwargs)
        self.db.add(item)
        self.db.flush()
        return item

    def all_kots_ready(self, order_id: UUID) -> bool:
        """
        Returns True only if every KOT for this order
        is in READY state. Used to auto-transition order to READY.
        """
        kots = (
            self.db.query(KOT)
            .filter(KOT.order_id == order_id)
            .filter(KOT.status != KOTStatus.CANCELLED)
            .all()
        )
        if not kots:
            return False
        return all(k.status == KOTStatus.READY for k in kots)