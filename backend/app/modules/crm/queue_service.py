# app/modules/crm/queue_service.py

"""
Waitlist / queue management.

Replaces the JSON-file-based queue_manager.py with a DB-backed
implementation. All queue state lives in PostgreSQL.

Excel logging is replaced by DB records queryable via reports.
"""

from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.crm.models import WaitlistEntry
from app.modules.crm.schemas import WaitlistEntryCreate, WaitlistStatusUpdate


# Valid queue state transitions
_QUEUE_TRANSITIONS: dict[str, set[str]] = {
    "waiting":   {"called", "cancelled"},
    "called":    {"seated", "no_show",  "waiting"},  # back to waiting if no answer
    "seated":    set(),   # terminal
    "cancelled": set(),   # terminal
    "no_show":   set(),   # terminal
}


class QueueService:

    def __init__(self, db: Session):
        self.db = db

    def add_to_queue(
        self,
        data:     WaitlistEntryCreate,
        added_by: UUID,
    ) -> WaitlistEntry:
        """Add a party to the waitlist."""

        # Calculate next queue position
        last = (
            self.db.query(WaitlistEntry)
            .filter(WaitlistEntry.status == "waiting")
            .order_by(WaitlistEntry.queue_position.desc())
            .first()
        )
        next_position = (last.queue_position + 1) if last and last.queue_position else 1

        entry = WaitlistEntry(
            customer_name=data.customer_name,
            phone=data.phone,
            party_size=data.party_size,
            notes=data.notes,
            status="waiting",
            queue_position=next_position,
            added_by=added_by,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry

    def get_active_queue(self) -> List[WaitlistEntry]:
        """All entries currently waiting or called — ordered by position."""
        return (
            self.db.query(WaitlistEntry)
            .filter(WaitlistEntry.status.in_(["waiting", "called"]))
            .order_by(WaitlistEntry.queue_position.asc())
            .all()
        )

    def update_status(
        self,
        entry_id:   UUID,
        new_status: str,
    ) -> WaitlistEntry:
        entry = self._get_or_404(entry_id)

        allowed = _QUEUE_TRANSITIONS.get(entry.status, set())
        if new_status not in allowed:
            raise ValueError(
                f"Cannot transition queue entry from "
                f"'{entry.status}' to '{new_status}'. "
                f"Allowed: {allowed or 'none (terminal)'}"
            )

        entry.status = new_status

        # Clear position when no longer actively waiting
        if new_status in {"seated", "cancelled", "no_show"}:
            entry.queue_position = None
            self._reorder_queue()

        self.db.commit()
        self.db.refresh(entry)
        return entry

    def update_party_size(
        self,
        entry_id:   UUID,
        party_size: int,
    ) -> WaitlistEntry:
        """Update party size — common when group arrives with extras."""
        entry = self._get_or_404(entry_id)
        if entry.status not in {"waiting", "called"}:
            raise ValueError(
                "Party size can only be updated for WAITING or CALLED entries"
            )
        entry.party_size = party_size
        self.db.commit()
        self.db.refresh(entry)
        return entry

    # ── Internal ──────────────────────────────────────────────────────────────

    def _get_or_404(self, entry_id: UUID) -> WaitlistEntry:
        entry = self.db.query(WaitlistEntry).filter(
            WaitlistEntry.id == entry_id
        ).first()
        if not entry:
            raise ValueError(f"Waitlist entry {entry_id} not found")
        return entry

    def _reorder_queue(self) -> None:
        """
        Resequence queue positions after a removal.
        Keeps positions contiguous — no gaps.
        """
        waiting = (
            self.db.query(WaitlistEntry)
            .filter(WaitlistEntry.status.in_(["waiting", "called"]))
            .order_by(WaitlistEntry.queue_position.asc().nulls_last())
            .all()
        )
        for i, entry in enumerate(waiting, start=1):
            entry.queue_position = i
        self.db.flush()