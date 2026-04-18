"""
Role: Business Logic Layer (Pricing)

This module handles business logic related to pricing, taxes, and discounts.
"""

from typing import List
from .schemas import MenuItemRead

TAX_RATE = 0.05 # 5% default tax

def calculate_tax(price: float) -> float:
    """Calculates the tax amount for a given price."""
    return round(price * TAX_RATE, 2)

def calculate_total(price: float) -> float:
    """Calculates the total price including tax."""
    return round(price + calculate_tax(price), 2)

def format_currency(amount: float, currency_symbol: str = "₹") -> str:
    """Formats a float as a currency string."""
    return f"{currency_symbol}{amount:.2f}"

def generate_receipt(items: List[MenuItemRead]) -> dict:
    """Generates a simple receipt summary for a list of items."""
    subtotal = sum(item.price for item in items if item.available)
    tax = calculate_tax(subtotal)
    total = calculate_total(subtotal)

    return {
        "subtotal": subtotal,
        "tax": tax,
        "total": total,
        "currency_formatted_total": format_currency(total)
    }
