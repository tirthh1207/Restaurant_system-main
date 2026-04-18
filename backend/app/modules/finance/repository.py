# app/modules/finance/repository.py

from typing import Optional
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.finance.models import Invoice


class InvoiceRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, invoice_id: UUID) -> Optional[Invoice]:
        return (
            self.db.query(Invoice)
            .filter(Invoice.id == invoice_id)
            .first()
        )

    def get_by_order_id(self, order_id: UUID) -> Optional[Invoice]:
        return (
            self.db.query(Invoice)
            .filter(Invoice.order_id == order_id)
            .first()
        )

    def get_by_invoice_number(self, invoice_number: str) -> Optional[Invoice]:
        return (
            self.db.query(Invoice)
            .filter(Invoice.invoice_number == invoice_number)
            .first()
        )

    def create(self, **kwargs) -> Invoice:
        invoice = Invoice(**kwargs)
        self.db.add(invoice)
        self.db.flush()
        return invoice