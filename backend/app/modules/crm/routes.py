# app/modules/crm/routes.py

from typing import List
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DbSession, AnyStaff, ManagerOrAbove
from app.modules.crm.schemas import (
    WaitlistEntryCreate, WaitlistStatusUpdate, WaitlistEntryRead,
    FeedbackCreate, FeedbackRead,
)
from app.modules.crm.queue_service import QueueService
from app.modules.crm.feedback import FeedbackService

router = APIRouter(prefix="/crm", tags=["CRM"])


# ── Queue / Waitlist ──────────────────────────────────────────────────────────

@router.post(
    "/waitlist",
    response_model=WaitlistEntryRead,
    status_code=status.HTTP_201_CREATED,
)
def add_to_waitlist(
    data:  WaitlistEntryCreate,
    db:    DbSession,
    staff: AnyStaff,
):
    try:
        return QueueService(db).add_to_queue(data, added_by=staff.staff_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/waitlist", response_model=List[WaitlistEntryRead])
def get_active_queue(db: DbSession, _: AnyStaff):
    return QueueService(db).get_active_queue()


@router.patch(
    "/waitlist/{entry_id}/status",
    response_model=WaitlistEntryRead,
)
def update_queue_status(
    entry_id: UUID,
    data:     WaitlistStatusUpdate,
    db:       DbSession,
    _:        AnyStaff,
):
    try:
        return QueueService(db).update_status(entry_id, data.status)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.patch(
    "/waitlist/{entry_id}/party-size",
    response_model=WaitlistEntryRead,
)
def update_party_size(
    entry_id:   UUID,
    party_size: int,
    db:         DbSession,
    _:          AnyStaff,
):
    try:
        return QueueService(db).update_party_size(entry_id, party_size)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# ── Feedback ──────────────────────────────────────────────────────────────────

@router.post(
    "/feedback",
    response_model=FeedbackRead,
    status_code=status.HTTP_201_CREATED,
)
def submit_feedback(data: FeedbackCreate, db: DbSession):
    """Public endpoint — no auth required for customer feedback."""
    try:
        return FeedbackService(db).submit_feedback(data)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/feedback/summary")
def feedback_summary(db: DbSession, _: ManagerOrAbove):
    return FeedbackService(db).get_summary()