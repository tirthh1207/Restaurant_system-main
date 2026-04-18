# app/modules/finance/expenses.py

from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.modules.finance.models import Expense
from app.modules.finance.schemas import ExpenseCreate, ExpenseFilter


class ExpenseService:

    def __init__(self, db: Session):
        self.db = db

    def record_expense(
        self,
        data:        ExpenseCreate,
        recorded_by: UUID,
    ) -> Expense:
        if data.amount <= 0:
            raise ValueError("Expense amount must be positive")

        expense = Expense(
            category=data.category,
            description=data.description,
            amount=data.amount,
            expense_date=data.expense_date,
            gst_amount=data.gst_amount,
            vendor_name=data.vendor_name,
            vendor_gstin=data.vendor_gstin,
            payment_method=data.payment_method,
            reference_no=data.reference_no,
            notes=data.notes,
            recorded_by=recorded_by,
        )
        self.db.add(expense)
        self.db.commit()
        self.db.refresh(expense)
        return expense

    def get_expenses(
        self,
        filters: ExpenseFilter,
    ) -> List[Expense]:
        q = self.db.query(Expense)

        if filters.category:
            q = q.filter(Expense.category == filters.category)
        if filters.date_from:
            q = q.filter(Expense.expense_date >= filters.date_from)
        if filters.date_to:
            q = q.filter(Expense.expense_date <= filters.date_to)

        return (
            q.order_by(Expense.expense_date.desc())
            .offset(filters.skip)
            .limit(filters.limit)
            .all()
        )

    def get_total_expenses(
        self,
        date_from: str,
        date_to:   str,
        category:  Optional[str] = None,
    ) -> Decimal:
        expenses = self.get_expenses(
            ExpenseFilter(
                date_from=date_from,
                date_to=date_to,
                category=category,
                skip=0,
                limit=10000,
            )
        )
        return sum((e.amount for e in expenses), Decimal("0.00"))