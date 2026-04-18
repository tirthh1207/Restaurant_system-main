# app/modules/pos/service.py

from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.core.constants import PaymentMethod, PaymentStatus, OrderStatus
from app.modules.pos.models import POSSession
from app.modules.pos.repository import POSSessionRepository
from app.modules.pos.schemas import (
    POSSessionOpen, POSSessionClose,
    QuickOrderRequest, SplitPaymentRequest,
)
from app.modules.orders.service import OrderService
from app.modules.orders.schemas import PaymentCreate, OrderStatusUpdate
from app.modules.orders.models import Order, Payment
from app.modules.kitchen.kot_service import KOTService


class POSService:

    def __init__(self, db: Session):
        self.db          = db
        self.repo        = POSSessionRepository(db)
        self.order_svc   = OrderService(db)
        self.kot_svc     = KOTService(db)

    # ── Session Management ────────────────────────────────────────────────────

    def open_session(
        self,
        data:      POSSessionOpen,
        opened_by: UUID,
    ) -> POSSession:
        """
        Opens a new POS session for a terminal.
        Raises if a session is already open on that terminal.
        """
        existing = self.repo.get_open_session(data.terminal_id)
        if existing:
            raise ValueError(
                f"Terminal '{data.terminal_id}' already has an open session. "
                f"Close it before opening a new one."
            )

        session = self.repo.create(
            terminal_id=data.terminal_id,
            opened_by=opened_by,
            opening_float=data.opening_float,
            notes=data.notes,
            is_open=True,
        )
        self.db.commit()
        self.db.refresh(session)
        return session

    def close_session(
        self,
        session_id: UUID,
        data:       POSSessionClose,
        closed_by:  UUID,
    ) -> POSSession:
        """
        Closes a POS session.

        Calculates:
        - expected_cash = opening_float + total cash payments in session
        - cash_discrepancy = actual_cash - expected_cash
        - sales summary across all payment methods
        """
        session = self._get_open_session_or_404(session_id)

        # Pull all successful payments made during this session's orders
        payments = self._get_session_payments(session)

        # Calculate expected cash
        cash_payments   = [p for p in payments if p.method == PaymentMethod.CASH]
        total_cash_in   = sum(p.amount for p in cash_payments) if cash_payments \
                          else Decimal("0.00")
        expected_cash   = session.opening_float + total_cash_in
        discrepancy     = data.actual_cash - expected_cash

        # Sales summary by method
        def _sum_by_method(method: str) -> Decimal:
            return sum(
                (p.amount for p in payments if p.method == method),
                Decimal("0.00"),
            )

        # Order-level stats
        order_ids    = list({p.order_id for p in payments})
        total_orders = len(order_ids)

        # Discount totals from closed orders in this session
        total_discounts = self._get_session_discounts(order_ids)

        # Freeze summary onto session
        session.is_open          = False
        session.closed_by        = closed_by
        session.actual_cash      = data.actual_cash
        session.expected_cash    = expected_cash
        session.cash_discrepancy = discrepancy
        session.notes            = data.notes or session.notes
        session.total_orders     = Decimal(str(total_orders))
        session.total_sales      = sum(p.amount for p in payments) \
                                   if payments else Decimal("0.00")
        session.total_cash       = _sum_by_method(PaymentMethod.CASH)
        session.total_card       = _sum_by_method(PaymentMethod.CARD)
        session.total_upi        = _sum_by_method(PaymentMethod.UPI)
        session.total_discounts  = total_discounts

        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session(self, session_id: UUID) -> POSSession:
        session = self.repo.get_by_id(session_id)
        if not session:
            raise ValueError(f"POS session {session_id} not found")
        return session

    # ── Quick Order ───────────────────────────────────────────────────────────

    def quick_order(
        self,
        data:       QuickOrderRequest,
        staff_id:   UUID,
    ) -> Order:
        """
        Counter/takeaway fast path:
        create → confirm → generate KOT → generate bill

        All in one call. Cashier then records payment separately.

        Rules:
        - Session must be open
        - Order type must be TAKEAWAY or DELIVERY
          (dine-in has a longer lifecycle, not appropriate for quick-order)
        """
        session = self._get_open_session_or_404(data.session_id)

        if data.order.order_type not in {"takeaway", "delivery"}:
            raise ValueError(
                "Quick order is only supported for TAKEAWAY or DELIVERY orders. "
                "Use the standard order flow for dine-in."
            )

        # Step 1 — Create order (DRAFT)
        order = self.order_svc.create_order(data.order, created_by=staff_id)

        # Step 2 — Confirm (DRAFT → CONFIRMED)
        order = self.order_svc.transition_status(order.id, OrderStatus.CONFIRMED)

        # Step 3 — Generate KOT (CONFIRMED → PREPARING)
        self.kot_svc.generate_kot(order.id)

        # Step 4 — Mark as SERVED (kitchen skipped for quick counter orders)
        order = self.order_svc.transition_status(order.id, OrderStatus.READY)
        order = self.order_svc.transition_status(order.id, OrderStatus.SERVED)

        # Step 5 — Generate bill (SERVED → BILLED)
        order = self.order_svc.generate_bill(order.id)

        return order

    # ── Split Payment ─────────────────────────────────────────────────────────

    def record_split_payment(
        self,
        order_id: UUID,
        data:     SplitPaymentRequest,
    ) -> Order:
        """
        Records multiple payment legs for a single billed order.
        Validates that combined payments do not exceed grand_total.

        Example: ₹200 total → ₹100 cash + ₹100 UPI
        """
        self._get_open_session_or_404(data.session_id)

        order = self.order_svc.get_order(order_id)
        if order.status != OrderStatus.BILLED:
            raise ValueError(
                "Split payment can only be applied to BILLED orders"
            )

        # Validate total payment doesn't exceed grand_total
        total_tendered = sum(p.amount for p in data.payments)
        if total_tendered > order.grand_total:
            raise ValueError(
                f"Total tendered ₹{total_tendered} exceeds "
                f"bill amount ₹{order.grand_total}"
            )

        if total_tendered < order.grand_total:
            raise ValueError(
                f"Total tendered ₹{total_tendered} is less than "
                f"bill amount ₹{order.grand_total}. "
                f"Partial payment not supported here — use record_payment instead."
            )

        for payment in data.payments:
            self.order_svc.record_payment(order_id, payment)

        # Refresh and return final order state
        return self.order_svc.get_order(order_id)

    # ── Internal ──────────────────────────────────────────────────────────────

    def _get_open_session_or_404(self, session_id: UUID) -> POSSession:
        session = self.repo.get_open_session_by_id(session_id)
        if not session:
            raise ValueError(
                f"No open POS session found with ID {session_id}. "
                f"Open a session before processing orders."
            )
        return session

    def _get_session_payments(self, session: POSSession) -> list[Payment]:
        """
        Retrieves all successful payments linked to orders
        created during this session's lifetime.
        """
        return (
            self.db.query(Payment)
            .join(Order, Payment.order_id == Order.id)
            .filter(
                and_(
                    Payment.status == PaymentStatus.SUCCESS,
                    Order.created_at >= session.created_at,
                    Order.created_at <= session.updated_at,
                )
            )
            .all()
        )

    def _get_session_discounts(self, order_ids: list[UUID]) -> Decimal:
        """
        Sums discount amounts from all paid orders in this session.
        """
        if not order_ids:
            return Decimal("0.00")

        orders = (
            self.db.query(Order)
            .filter(
                and_(
                    Order.id.in_(order_ids),
                    Order.discount.isnot(None),
                )
            )
            .all()
        )
        return sum(
            (o.discount for o in orders if o.discount),
            Decimal("0.00"),
        )