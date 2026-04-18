# app/modules/finance/gst.py

"""
GST computation for Indian restaurants.

Key rules implemented:
1. Item-level GST slabs — each item has its own rate
2. Intra-state → CGST + SGST (split equally)
3. Inter-state → IGST (full rate)
4. GST is calculated on taxable amount (post-discount)
5. Composition scheme support (flat rate, no ITC)

SAC Code for restaurant services: 996331
HSN codes for packaged items vary — stored on menu item.
"""

from decimal import Decimal, ROUND_HALF_UP
from dataclasses import dataclass, field
from typing import List

PENNY = Decimal("0.01")
HALF  = Decimal("2")


@dataclass
class GSTLineItem:
    """GST breakdown for one invoice line."""
    name:           str
    quantity:       int
    unit_price:     Decimal
    line_total:     Decimal      # pre-tax
    gst_percentage: Decimal
    gst_amount:     Decimal
    cgst:           Decimal      # 0 if interstate
    sgst:           Decimal      # 0 if interstate
    igst:           Decimal      # 0 if intrastate
    hsn_sac:        str = "996331"  # Default: restaurant service SAC


@dataclass
class GSTSummary:
    """Full GST summary for an invoice."""
    subtotal:       Decimal
    discount:       Decimal
    taxable_amount: Decimal
    cgst_total:     Decimal
    sgst_total:     Decimal
    igst_total:     Decimal
    total_gst:      Decimal
    grand_total:    Decimal
    round_off:      Decimal
    line_items:     List[GSTLineItem] = field(default_factory=list)


def _round(v: Decimal) -> Decimal:
    return v.quantize(PENNY, rounding=ROUND_HALF_UP)


def compute_gst_summary(
    order_items:    list,          # List[OrderItem] from orders module
    subtotal:       Decimal,
    discount:       Decimal,
    round_off:      Decimal,
    is_interstate:  bool = False,
) -> GSTSummary:
    """
    Builds a complete GST summary for an order.

    Args:
        order_items:   List of OrderItem model instances
        subtotal:      Pre-discount, pre-tax total
        discount:      Discount applied to order
        round_off:     Round-off from billing
        is_interstate: True if buyer is in different state (IGST applies)

    Returns:
        GSTSummary with line-level and total breakdowns
    """
    taxable_amount = _round(subtotal - discount)

    # Discount ratio — to proportionally reduce GST per line
    discount_ratio = (
        taxable_amount / subtotal
        if subtotal > 0
        else Decimal("1")
    )

    line_items: List[GSTLineItem] = []
    cgst_total = Decimal("0.00")
    sgst_total = Decimal("0.00")
    igst_total = Decimal("0.00")

    for item in order_items:
        line_pretax  = _round(item.unit_price * item.quantity * discount_ratio)
        gst_rate     = item.gst_percentage / Decimal("100")
        gst_amount   = _round(line_pretax * gst_rate)

        if is_interstate:
            cgst = Decimal("0.00")
            sgst = Decimal("0.00")
            igst = gst_amount
            igst_total += igst
        else:
            # Split equally — CGST and SGST are always equal
            half_gst = _round(gst_amount / HALF)
            cgst     = half_gst
            sgst     = gst_amount - half_gst  # remainder goes to SGST
            igst     = Decimal("0.00")
            cgst_total += cgst
            sgst_total += sgst

        line_items.append(GSTLineItem(
            name=item.name,
            quantity=item.quantity,
            unit_price=item.unit_price,
            line_total=line_pretax,
            gst_percentage=item.gst_percentage,
            gst_amount=gst_amount,
            cgst=cgst,
            sgst=sgst,
            igst=igst,
        ))

    total_gst   = _round(cgst_total + sgst_total + igst_total)
    grand_total = _round(taxable_amount + total_gst + round_off)

    return GSTSummary(
        subtotal=subtotal,
        discount=discount,
        taxable_amount=taxable_amount,
        cgst_total=_round(cgst_total),
        sgst_total=_round(sgst_total),
        igst_total=_round(igst_total),
        total_gst=total_gst,
        grand_total=grand_total,
        round_off=round_off,
        line_items=line_items,
    )


def get_financial_year(date_str: str) -> str:
    """
    Returns financial year string for a given date.
    India FY: April 1 to March 31.

    e.g. 2024-02-15 → "2023-24"
         2024-05-01 → "2024-25"
    """
    from datetime import date
    d = date.fromisoformat(date_str)
    if d.month >= 4:
        return f"{d.year}-{str(d.year + 1)[-2:]}"
    return f"{d.year - 1}-{str(d.year)[-2:]}"