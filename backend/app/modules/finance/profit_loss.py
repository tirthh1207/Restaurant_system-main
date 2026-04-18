# app/modules/finance/profit_loss.py

"""
Profit & Loss computation.

P&L = Revenue - COGS - Operating Expenses

Revenue      = sum of grand_total of all PAID orders in period
COGS         = sum of (unit_cost × quantity) from StockLedger deduction entries
Gross Profit = Revenue - COGS
Net Profit   = Gross Profit - Operating Expenses
"""

from decimal import Decimal
from dataclasses import dataclass
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import and_, func

from app.modules.orders.models import Order, Payment
from app.modules.inventory.models import StockLedger
from app.modules.finance.expenses import ExpenseService
from app.modules.finance.schemas import ExpenseFilter
from app.core.constants import OrderStatus, PaymentStatus


@dataclass
class PLResult:
    period_from:        str
    period_to:          str
    revenue:            Decimal
    cogs:               Decimal
    gross_profit:       Decimal
    gross_margin_pct:   Decimal
    operating_expenses: Decimal
    net_profit:         Decimal
    net_margin_pct:     Decimal
    total_orders:       int
    total_discounts:    Decimal
    total_gst_collected: Decimal


class ProfitLossService:

    def __init__(self, db: Session):
        self.db          = db
        self.expense_svc = ExpenseService(db)

    def compute(
        self,
        date_from: str,
        date_to:   str,
    ) -> PLResult:
        """
        Computes P&L for a given date range.
        Both dates are inclusive, format: YYYY-MM-DD
        """

        # ── Revenue ───────────────────────────────────────────────────────────
        paid_orders = (
            self.db.query(Order)
            .filter(
                and_(
                    Order.status == OrderStatus.PAID,
                    func.date(Order.created_at) >= date_from,
                    func.date(Order.created_at) <= date_to,
                )
            )
            .all()
        )

        revenue          = sum(
                             (o.grand_total for o in paid_orders if o.grand_total),
                             Decimal("0.00")
                           )
        total_discounts  = sum(
                             (o.discount for o in paid_orders if o.discount),
                             Decimal("0.00")
                           )
        total_gst        = sum(
                             (o.gst_amount for o in paid_orders if o.gst_amount),
                             Decimal("0.00")
                           )
        total_orders     = len(paid_orders)

        # ── COGS (from stock ledger deductions) ───────────────────────────────
        cogs_entries = (
            self.db.query(StockLedger)
            .filter(
                and_(
                    StockLedger.entry_type == "deduction",
                    StockLedger.unit_cost.isnot(None),
                    func.date(StockLedger.created_at) >= date_from,
                    func.date(StockLedger.created_at) <= date_to,
                )
            )
            .all()
        )

        cogs = sum(
            abs(e.quantity_change) * e.unit_cost
            for e in cogs_entries
            if e.unit_cost
        )
        cogs = cogs.quantize(Decimal("0.01")) if cogs else Decimal("0.00")

        # ── Gross Profit ──────────────────────────────────────────────────────
        gross_profit = revenue - cogs
        gross_margin = (
            (gross_profit / revenue * 100).quantize(Decimal("0.01"))
            if revenue > 0
            else Decimal("0.00")
        )

        # ── Operating Expenses ────────────────────────────────────────────────
        op_expenses = self.expense_svc.get_total_expenses(
            date_from=date_from,
            date_to=date_to,
        )

        # ── Net Profit ────────────────────────────────────────────────────────
        net_profit  = gross_profit - op_expenses
        net_margin  = (
            (net_profit / revenue * 100).quantize(Decimal("0.01"))
            if revenue > 0
            else Decimal("0.00")
        )

        return PLResult(
            period_from=date_from,
            period_to=date_to,
            revenue=revenue,
            cogs=cogs,
            gross_profit=gross_profit,
            gross_margin_pct=gross_margin,
            operating_expenses=op_expenses,
            net_profit=net_profit,
            net_margin_pct=net_margin,
            total_orders=total_orders,
            total_discounts=total_discounts,
            total_gst_collected=total_gst,
        )