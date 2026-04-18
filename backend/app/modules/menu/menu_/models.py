"""
Role: Data Access Layer

This module defines the SQLAlchemy database models and the database connection
setup for the menu system. It includes the `Category` and `MenuItem` models.
"""

from sqlalchemy import Column, Integer, String, Float, Boolean, ForeignKey, create_engine
from sqlalchemy.orm import relationship, declarative_base, sessionmaker

SQLALCHEMY_DATABASE_URL = "sqlite:///./menu.db"
# If using a different database, change the URL here. e.g.:
# SQLALCHEMY_DATABASE_URL = "postgresql://user:password@postgresserver/db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

# Dependency to get the database session
def get_db():
    """Yields a database session and ensures it is closed after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class Category(Base):
    """
    SQLAlchemy model representing a menu category (e.g., 'Starters', 'Main Course').
    """
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, nullable=False)
    description = Column(String, nullable=True)

    items = relationship("MenuItem", back_populates="category")


class MenuItem(Base):
    """
    SQLAlchemy model representing an individual menu item.
    """
    __tablename__ = "menu_items"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True, nullable=False)
    description = Column(String, nullable=True)
    price = Column(Float, nullable=False)
    image = Column(String, nullable=True)
    available = Column(Boolean, default=True)
    
    category_id = Column(Integer, ForeignKey("categories.id"), nullable=False)
    category = relationship("Category", back_populates="items")
