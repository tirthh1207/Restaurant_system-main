# app/modules/menu/pricing.py

from decimal import Decimal, ROUND_HALF_UP
from typing import NamedTuple


PENNY = Decimal("0.01")


class PriceBreakdown(NamedTuple):
    base_price:  Decimal
    gst_rate:    Decimal   # e.g. Decimal("0.05") for 5%
    gst_amount:  Decimal
    total:       Decimal


def calculate_gst(base_price: Decimal, gst_percentage: Decimal) -> Decimal:
    """
    Calculate GST amount from base price and GST percentage.

    Args:
        base_price:     Item price before tax (Decimal)
        gst_percentage: GST rate as a percentage, e.g. Decimal("5") for 5%

    Returns:
        GST amount rounded to 2 decimal places
    """
    if gst_percentage < 0:
        raise ValueError("GST percentage cannot be negative")

    rate = gst_percentage / Decimal("100")
    return (base_price * rate).quantize(PENNY, rounding=ROUND_HALF_UP)


def calculate_item_total(
    base_price: Decimal,
    gst_percentage: Decimal,
) -> PriceBreakdown:
    """
    Full price breakdown for a single menu item.
    """
    gst_amount = calculate_gst(base_price, gst_percentage)
    total = base_price + gst_amount

    return PriceBreakdown(
        base_price=base_price,
        gst_rate=gst_percentage / Decimal("100"),
        gst_amount=gst_amount,
        total=total,
    )


def apply_discount_flat(price: Decimal, discount: Decimal) -> Decimal:
    """Apply a flat discount. Result cannot go below zero."""
    if discount < 0:
        raise ValueError("Discount cannot be negative")
    return max(Decimal("0.00"), price - discount)


def apply_discount_percentage(price: Decimal, percentage: Decimal) -> Decimal:
    """Apply a percentage discount."""
    if not (0 <= percentage <= 100):
        raise ValueError("Discount percentage must be between 0 and 100")
    discount = (price * percentage / Decimal("100")).quantize(
        PENNY, rounding=ROUND_HALF_UP
    )
    return price - discount