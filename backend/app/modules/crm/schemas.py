# app/modules/crm/schemas.py

from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ── Waitlist ──────────────────────────────────────────────────────────────────

class WaitlistEntryCreate(BaseModel):
    customer_name: str     = Field(..., min_length=1, max_length=200)
    phone:         str     = Field(..., min_length=10)
    party_size:    int     = Field(..., ge=1, le=50)
    notes:         Optional[str] = None


class WaitlistStatusUpdate(BaseModel):
    status: str = Field(..., pattern="^(called|seated|cancelled|no_show|waiting)$")


class WaitlistEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:             UUID
    customer_name:  str
    phone:          str
    party_size:     int
    status:         str
    queue_position: Optional[int]
    notes:          Optional[str]


# ── Feedback ──────────────────────────────────────────────────────────────────

class FeedbackCreate(BaseModel):
    order_id:        Optional[UUID] = None
    overall_rating:  int            = Field(..., ge=1, le=5)
    food_rating:     Optional[int]  = Field(None, ge=1, le=5)
    service_rating:  Optional[int]  = Field(None, ge=1, le=5)
    ambience_rating: Optional[int]  = Field(None, ge=1, le=5)
    comment:         Optional[str]  = None
    is_public:       bool           = False


class FeedbackRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id:              UUID
    order_id:        Optional[UUID]
    overall_rating:  int
    food_rating:     Optional[int]
    service_rating:  Optional[int]
    ambience_rating: Optional[int]
    comment:         Optional[str]