# app/modules/orders/calculations.py

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import List

from app.core.constants import DiscountType

PENNY     = Decimal("0.01")
ONE_RUPEE = Decimal("1")


@dataclass
class OrderItemInput:
    """Input for bill calculation — not a DB model."""
    unit_price:     Decimal
    quantity:       int
    gst_percentage: Decimal


@dataclass
class BillResult:
    """Output of a full bill calculation."""
    subtotal:    Decimal
    discount:    Decimal
    taxable:     Decimal
    gst_amount:  Decimal
    total:       Decimal
    round_off:   Decimal
    grand_total: Decimal
    line_totals: List[Decimal] = field(default_factory=list)


def _round(value: Decimal) -> Decimal:
    return value.quantize(PENNY, rounding=ROUND_HALF_UP)


def _round_off(value: Decimal) -> Decimal:
    """
    Returns the round-off adjustment to nearest rupee.
    Common in Indian billing — e.g. ₹120.70 → round_off = +0.30 → grand_total = ₹121
    """
    rounded = value.quantize(ONE_RUPEE, rounding=ROUND_HALF_UP)
    return _round(rounded - value)


def calculate_discount(
    subtotal:       Decimal,
    discount_type:  str | None,
    discount_value: Decimal | None,
) -> Decimal:
    """
    Calculate discount amount from subtotal.
    Returns Decimal("0.00") if no discount provided.
    """
    if not discount_type or not discount_value:
        return Decimal("0.00")

    if discount_type == DiscountType.FLAT:
        if discount_value > subtotal:
            raise ValueError(
                f"Flat discount ₹{discount_value} exceeds subtotal ₹{subtotal}"
            )
        return _round(discount_value)

    if discount_type == DiscountType.PERCENTAGE:
        if not (Decimal("0") < discount_value <= Decimal("100")):
            raise ValueError(
                f"Discount percentage must be between 0 and 100, got {discount_value}"
            )
        return _round(subtotal * discount_value / Decimal("100"))

    raise ValueError(f"Unknown discount type: '{discount_type}'")


def calculate_bill(
    items:          List[OrderItemInput],
    discount_type:  str | None = None,
    discount_value: Decimal | None = None,
    apply_round_off: bool = True,
) -> BillResult:
    """
    Full bill calculation for an order.

    GST is calculated per-item at item's own GST slab,
    then summed — not applied as a flat rate on total.
    This is GST-compliant for India (item-level slab taxation).
    """
    if not items:
        raise ValueError("Cannot calculate bill for an order with no items")

    line_totals: List[Decimal] = []
    gst_total = Decimal("0.00")

    for item in items:
        if item.quantity <= 0:
            raise ValueError("Item quantity must be positive")
        if item.unit_price <= 0:
            raise ValueError("Item unit price must be positive")

        line = _round(item.unit_price * item.quantity)
        gst  = _round(line * item.gst_percentage / Decimal("100"))

        line_totals.append(line)
        gst_total += gst

    subtotal = _round(sum(line_totals))
    discount = calculate_discount(subtotal, discount_type, discount_value)
    taxable  = _round(subtotal - discount)

    # Recalculate GST on taxable amount if discount was applied
    # proportional reduction across items
    if discount > 0:
        discount_ratio = taxable / subtotal if subtotal else Decimal("1")
        gst_total = _round(gst_total * discount_ratio)

    total       = _round(taxable + gst_total)
    roff        = _round_off(total) if apply_round_off else Decimal("0.00")
    grand_total = _round(total + roff)

    return BillResult(
        subtotal=subtotal,
        discount=discount,
        taxable=taxable,
        gst_amount=_round(gst_total),
        total=total,
        round_off=roff,
        grand_total=grand_total,
        line_totals=line_totals,
    )