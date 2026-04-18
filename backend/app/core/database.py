# app/core/database.py

import uuid
from datetime import datetime, timezone

from sqlalchemy import create_engine, Column, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session
from sqlalchemy.pool import NullPool

from app.core.config import settings


# ── Engine ────────────────────────────────────────────────────────────────────

def _build_engine():
    """
    Build the SQLAlchemy engine from settings.
    NullPool is used in test environments to avoid connection leaking.
    """
    kwargs = {
        "echo": settings.DB_ECHO,
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_timeout": settings.DB_POOL_TIMEOUT,
        "pool_pre_ping": True,  # Detects stale connections before using them
    }

    # NullPool is safer for test environments
    if settings.ENVIRONMENT == "test":
        kwargs = {"echo": settings.DB_ECHO, "poolclass": NullPool}

    return create_engine(str(settings.DATABASE_URL), **kwargs)


engine = _build_engine()

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,  # Prevents lazy-load errors after commit
)


# ── Base Model ────────────────────────────────────────────────────────────────

class Base(DeclarativeBase):
    """
    All SQLAlchemy models inherit from this Base.

    Provides:
    - UUID primary key
    - created_at / updated_at audit timestamps (UTC)

    Tables must define __tablename__.
    """

    id: uuid.UUID = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
        index=True,
    )

    created_at: datetime = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    updated_at: datetime = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.id}>"


# ── Session Dependency ─────────────────────────────────────────────────────────

def get_db() -> Session:
    """
    FastAPI dependency for injecting a DB session.

    Usage in routes:
        def my_route(db: Session = Depends(get_db)):
            ...

    The session is always closed after the request,
    even if an exception is raised.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()