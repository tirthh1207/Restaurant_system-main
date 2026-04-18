# app/modules/customers/repository.py

from typing import Optional, List
from uuid import UUID

from sqlalchemy.orm import Session, joinedload

from app.modules.customers.models import (
    Customer, LoyaltyAccount, LoyaltyTransaction
)


class CustomerRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, customer_id: UUID) -> Optional[Customer]:
        return (
            self.db.query(Customer)
            .options(joinedload(Customer.loyalty_account))
            .filter(Customer.id == customer_id)
            .first()
        )

    def get_by_phone(self, phone: str) -> Optional[Customer]:
        return (
            self.db.query(Customer)
            .options(joinedload(Customer.loyalty_account))
            .filter(Customer.phone == phone)
            .first()
        )

    def get_all(self, skip: int = 0, limit: int = 50) -> List[Customer]:
        return (
            self.db.query(Customer)
            .filter(Customer.is_active == True)
            .order_by(Customer.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    def create(self, **kwargs) -> Customer:
        customer = Customer(**kwargs)
        self.db.add(customer)
        self.db.flush()
        return customer

    def search(self, query: str, limit: int = 20) -> List[Customer]:
        """Search by name or phone (partial match)."""
        pattern = f"%{query}%"
        return (
            self.db.query(Customer)
            .filter(
                Customer.phone.ilike(pattern) |
                Customer.name.ilike(pattern)
            )
            .limit(limit)
            .all()
        )


class LoyaltyRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_customer(self, customer_id: UUID) -> Optional[LoyaltyAccount]:
        return (
            self.db.query(LoyaltyAccount)
            .filter(LoyaltyAccount.customer_id == customer_id)
            .first()
        )

    def create_account(self, customer_id: UUID) -> LoyaltyAccount:
        account = LoyaltyAccount(customer_id=customer_id)
        self.db.add(account)
        self.db.flush()
        return account

    def get_leaderboard(self, limit: int = 20) -> List[LoyaltyAccount]:
        return (
            self.db.query(LoyaltyAccount)
            .options(joinedload(LoyaltyAccount.customer))
            .filter(LoyaltyAccount.is_active == True)
            .order_by(LoyaltyAccount.current_points.desc())
            .limit(limit)
            .all()
        )

    def get_transactions(
        self,
        account_id: UUID,
        skip:  int = 0,
        limit: int = 50,
    ) -> List[LoyaltyTransaction]:
        return (
            self.db.query(LoyaltyTransaction)
            .filter(LoyaltyTransaction.account_id == account_id)
            .order_by(LoyaltyTransaction.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )