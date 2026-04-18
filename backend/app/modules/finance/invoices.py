# app/modules/finance/invoices.py

import json
from dataclasses import asdict
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import select, update

from app.core.config import settings
from app.modules.finance.models import Invoice, InvoiceSequence
from app.modules.finance.gst import compute_gst_summary, get_financial_year
from app.modules.finance.repository import InvoiceRepository
from app.modules.orders.repository import OrderRepository
from app.core.constants import OrderStatus


class InvoiceService:

    def __init__(self, db: Session):
        self.db         = db
        self.repo       = InvoiceRepository(db)
        self.order_repo = OrderRepository(db)

    def generate_invoice(
        self,
        order_id:      UUID,
        buyer_name:    str | None    = None,
        buyer_gstin:   str | None    = None,
        buyer_phone:   str | None    = None,
        buyer_address: str | None    = None,
        is_interstate: bool          = False,
    ) -> Invoice:
        """
        Generate a GST invoice for a PAID order.

        Rules:
        - Order must be PAID
        - One invoice per order (enforced by unique constraint)
        - Invoice number is sequential, gap-free, per financial year
        - All amounts are snapshots — never recomputed after generation

        Raises:
            ValueError: if order not found, not paid, or invoice already exists
        """
        order = self.order_repo.get_by_id(order_id)
        if not order:
            raise ValueError(f"Order {order_id} not found")

        if order.status != OrderStatus.PAID:
            raise ValueError(
                f"Invoice can only be generated for PAID orders. "
                f"Current status: '{order.status}'"
            )

        existing = self.repo.get_by_order_id(order_id)
        if existing:
            raise ValueError(
                f"Invoice already exists for order {order_id}: "
                f"{existing.invoice_number}"
            )

        # Build GST summary
        gst = compute_gst_summary(
            order_items=order.items,
            subtotal=order.subtotal,
            discount=order.discount or Decimal("0.00"),
            round_off=order.round_off or Decimal("0.00"),
            is_interstate=is_interstate,
        )

        # Generate sequential invoice number
        today          = date.today().isoformat()
        financial_year = get_financial_year(today)
        invoice_number = self._next_invoice_number(financial_year)

        # Determine invoice type
        invoice_type = "B2B" if buyer_gstin else "B2C"

        invoice = self.repo.create(
            invoice_number=invoice_number,
            invoice_type=invoice_type,
            financial_year=financial_year,
            order_id=order_id,

            # Seller snapshot from config
            seller_name=settings.CAFE_NAME,
            seller_gstin=settings.CAFE_GSTIN or None,
            seller_address=settings.CAFE_ADDRESS or None,

            # Buyer details
            buyer_name=buyer_name,
            buyer_gstin=buyer_gstin,
            buyer_phone=buyer_phone,
            buyer_address=buyer_address,

            # Amounts — from GST summary
            subtotal=gst.subtotal,
            discount=gst.discount,
            taxable_amount=gst.taxable_amount,
            cgst_amount=gst.cgst_total,
            sgst_amount=gst.sgst_total,
            igst_amount=gst.igst_total,
            round_off=gst.round_off,
            grand_total=gst.grand_total,

            # Classification
            is_interstate=is_interstate,

            # Immutable line items snapshot
            line_items_json=json.dumps(
                [asdict(line) for line in gst.line_items],
                default=str,
            ),
        )

        self.db.commit()
        self.db.refresh(invoice)
        return invoice

    def get_invoice(self, invoice_id: UUID) -> Invoice:
        invoice = self.repo.get_by_id(invoice_id)
        if not invoice:
            raise ValueError(f"Invoice {invoice_id} not found")
        return invoice

    def get_invoice_by_order(self, order_id: UUID) -> Invoice:
        invoice = self.repo.get_by_order_id(order_id)
        if not invoice:
            raise ValueError(f"No invoice found for order {order_id}")
        return invoice

    # ── Internal ──────────────────────────────────────────────────────────────

    def _next_invoice_number(self, financial_year: str) -> str:
        """
        Atomically increments and returns the next invoice number
        for the given financial year.

        Format: CMS/2024-25/00001
        This is GST-compliant — sequential, year-scoped, no gaps.

        Uses SELECT FOR UPDATE to prevent race conditions under
        concurrent invoice generation.
        """
        sequence = (
            self.db.query(InvoiceSequence)
            .filter(InvoiceSequence.financial_year == financial_year)
            .with_for_update()   # row-level lock
            .first()
        )

        if not sequence:
            sequence = InvoiceSequence(
                financial_year=financial_year,
                last_sequence_no=0,
            )
            self.db.add(sequence)
            self.db.flush()

        sequence.last_sequence_no += 1
        self.db.flush()

        prefix = settings.CAFE_NAME[:3].upper().replace(" ", "")
        return f"{prefix}/{financial_year}/{sequence.last_sequence_no:05d}"