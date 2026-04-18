# app/modules/pos/repository.py

from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.pos.models import POSSession


class POSSessionRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, session_id: UUID) -> Optional[POSSession]:
        return (
            self.db.query(POSSession)
            .filter(POSSession.id == session_id)
            .first()
        )

    def get_open_session(self, terminal_id: str) -> Optional[POSSession]:
        """
        Returns the currently open session for a terminal.
        Enforces one active session per terminal.
        """
        return (
            self.db.query(POSSession)
            .filter(
                POSSession.terminal_id == terminal_id,
                POSSession.is_open == True,
            )
            .first()
        )

    def get_open_session_by_id(self, session_id: UUID) -> Optional[POSSession]:
        return (
            self.db.query(POSSession)
            .filter(
                POSSession.id == session_id,
                POSSession.is_open == True,
            )
            .first()
        )

    def create(self, **kwargs) -> POSSession:
        session = POSSession(**kwargs)
        self.db.add(session)
        self.db.flush()
        return session