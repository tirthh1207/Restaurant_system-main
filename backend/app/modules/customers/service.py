# app/modules/customers/service.py

from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.customers.models import Customer
from app.modules.customers.repository import CustomerRepository
from app.modules.customers.schemas import (
    CustomerCreate, CustomerUpdate, normalise_phone
)


class CustomerService:

    def __init__(self, db: Session):
        self.db   = db
        self.repo = CustomerRepository(db)

    def create_customer(self, data: CustomerCreate) -> Customer:
        existing = self.repo.get_by_phone(data.phone)
        if existing:
            raise ValueError(
                f"Customer with phone {data.phone} already exists"
            )
        customer = self.repo.create(
            name=data.name,
            phone=data.phone,
            email=data.email,
            notes=data.notes,
        )
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def get_or_create_by_phone(
        self,
        phone: str,
        name:  str = "Guest",
    ) -> Customer:
        """
        Used at POS — customer may not be pre-registered.
        Creates a minimal record if not found.
        """
        phone    = normalise_phone(phone)
        customer = self.repo.get_by_phone(phone)
        if customer:
            return customer

        customer = self.repo.create(name=name, phone=phone)
        self.db.flush()
        return customer

    def update_customer(
        self,
        customer_id: UUID,
        data:        CustomerUpdate,
    ) -> Customer:
        customer = self.repo.get_by_id(customer_id)
        if not customer:
            raise ValueError(f"Customer {customer_id} not found")

        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(customer, field, value)

        self.db.commit()
        self.db.refresh(customer)
        return customer

    def get_customer(self, customer_id: UUID) -> Customer:
        customer = self.repo.get_by_id(customer_id)
        if not customer:
            raise ValueError(f"Customer {customer_id} not found")
        return customer

    def search(self, query: str) -> List[Customer]:
        return self.repo.search(query)

    def get_all(self, skip: int = 0, limit: int = 50) -> List[Customer]:
        return self.repo.get_all(skip=skip, limit=limit)