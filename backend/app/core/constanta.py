# app/core/constants.py

from enum import Enum


# ── Staff ─────────────────────────────────────────────────────────────────────

class StaffRole(str, Enum):
    ADMIN    = "admin"
    MANAGER  = "manager"
    CASHIER  = "cashier"
    KITCHEN  = "kitchen"
    WAITER   = "waiter"


# ── Orders ────────────────────────────────────────────────────────────────────

class OrderStatus(str, Enum):
    DRAFT      = "draft"       # Created, not yet confirmed
    CONFIRMED  = "confirmed"   # Sent to kitchen
    PREPARING  = "preparing"   # KOT acknowledged by kitchen
    READY      = "ready"       # Food ready, waiting for pickup/serve
    SERVED     = "served"      # Delivered to table/customer
    BILLED     = "billed"      # Bill generated
    PAID       = "paid"        # Payment received
    CANCELLED  = "cancelled"   # Cancelled before payment


class OrderType(str, Enum):
    DINE_IN    = "dine_in"
    TAKEAWAY   = "takeaway"
    DELIVERY   = "delivery"    # Aggregator or direct delivery


class PaymentMethod(str, Enum):
    CASH       = "cash"
    CARD       = "card"
    UPI        = "upi"
    WALLET     = "wallet"
    AGGREGATOR = "aggregator"  # Paid via Swiggy/Zomato


class PaymentStatus(str, Enum):
    PENDING    = "pending"
    SUCCESS    = "success"
    FAILED     = "failed"
    REFUNDED   = "refunded"


# ── Menu ──────────────────────────────────────────────────────────────────────

class MenuItemStatus(str, Enum):
    ACTIVE     = "active"
    INACTIVE   = "inactive"
    OUT_OF_STOCK = "out_of_stock"


class FoodType(str, Enum):
    VEG        = "veg"
    NON_VEG    = "non_veg"
    EGG        = "egg"


class MenuItemCategory(str, Enum):
    """
    Top-level grouping on the menu.
    Fine-grained categories are stored in the DB; this is a broad classification.
    """
    FOOD       = "food"
    BEVERAGE   = "beverage"
    DESSERT    = "dessert"
    COMBO      = "combo"
    ADD_ON     = "add_on"


# ── Kitchen ───────────────────────────────────────────────────────────────────

class KOTStatus(str, Enum):
    PENDING    = "pending"
    ACCEPTED   = "accepted"
    PREPARING  = "preparing"
    READY      = "ready"
    CANCELLED  = "cancelled"


# ── Inventory ─────────────────────────────────────────────────────────────────

class StockUnit(str, Enum):
    KG         = "kg"
    GRAM       = "gram"
    LITRE      = "litre"
    ML         = "ml"
    PIECE      = "piece"
    DOZEN      = "dozen"


class PurchaseOrderStatus(str, Enum):
    DRAFT      = "draft"
    SENT       = "sent"
    RECEIVED   = "received"
    CANCELLED  = "cancelled"


# ── Tax (GST India) ───────────────────────────────────────────────────────────

class GSTSlab(str, Enum):
    ZERO       = "0"
    FIVE       = "5"
    TWELVE     = "12"
    EIGHTEEN   = "18"
    TWENTYEIGHT = "28"


# ── Aggregators ───────────────────────────────────────────────────────────────

class AggregatorPlatform(str, Enum):
    SWIGGY     = "swiggy"
    ZOMATO     = "zomato"
    DIRECT     = "direct"


# ── Discounts ─────────────────────────────────────────────────────────────────

class DiscountType(str, Enum):
    FLAT       = "flat"        # Fixed amount off
    PERCENTAGE = "percentage"  # Percentage off subtotal


# ── Notifications ─────────────────────────────────────────────────────────────

class NotificationChannel(str, Enum):
    EMAIL      = "email"
    SMS        = "sms"
    WHATSAPP   = "whatsapp"
    PUSH       = "push"