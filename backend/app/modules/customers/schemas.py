# app/modules/customers/schemas.py

from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def normalise_phone(phone: str) -> str:
    """Normalize phone to +91XXXXXXXXXX."""
    p = phone.strip().replace(" ", "").replace("-", "")
    if not p.startswith("+"):
        if len(p) == 10:
            p = "+91" + p
        elif len(p) == 12 and p.startswith("91"):
            p = "+" + p
    return p


# ── Customer ──────────────────────────────────────────────────────────────────

class CustomerCreate(BaseModel):
    name:  str           = Field(..., min_length=1, max_length=200)
    phone: str           = Field(..., min_length=10)
    email: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        return normalise_phone(v)


class CustomerUpdate(BaseModel):
    name:  Optional[str] = None
    email: Optional[str] = None
    notes: Optional[str] = None


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:       UUID
    name:     str
    phone:    str
    email:    Optional[str]
    is_active: bool


class CustomerWithLoyalty(CustomerRead):
    loyalty_account: Optional["LoyaltyAccountRead"] = None


# ── Loyalty ───────────────────────────────────────────────────────────────────

class LoyaltyAccountRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:              UUID
    customer_id:     UUID
    current_points:  int
    total_earned:    int
    total_redeemed:  int
    total_spent:     Decimal
    total_visits:    int
    discount_value:  Decimal


class LoyaltyTransactionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:               UUID
    transaction_type: str
    points_delta:     int
    order_id:         Optional[UUID]
    order_amount:     Optional[Decimal]
    note:             Optional[str]
    created_at:       str


class RedeemPointsRequest(BaseModel):
    points_to_redeem: int   = Field(..., gt=0)
    order_id:         UUID
    order_total:      Decimal = Field(..., gt=0)


class ManualAdjustmentRequest(BaseModel):
    points_delta: int   = Field(..., description="Positive to add, negative to deduct")
    note:         str   = Field(..., min_length=1, max_length=300)


class LeaderboardEntry(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    customer_name:  str
    phone:          str
    current_points: int
    discount_value: Decimal
    total_visits:   int


# Forward ref
CustomerWithLoyalty.model_rebuild()