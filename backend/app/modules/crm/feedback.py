# app/modules/crm/feedback.py

from typing import List, Optional
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.modules.crm.models import CustomerFeedback
from app.modules.crm.schemas import FeedbackCreate


class FeedbackService:

    def __init__(self, db: Session):
        self.db = db

    def submit_feedback(
        self,
        data:        FeedbackCreate,
        customer_id: Optional[UUID] = None,
    ) -> CustomerFeedback:
        if not (1 <= data.overall_rating <= 5):
            raise ValueError("Overall rating must be between 1 and 5")

        for field in ["food_rating", "service_rating", "ambience_rating"]:
            val = getattr(data, field, None)
            if val is not None and not (1 <= val <= 5):
                raise ValueError(f"{field} must be between 1 and 5")

        feedback = CustomerFeedback(
            order_id=data.order_id,
            customer_id=customer_id,
            food_rating=data.food_rating,
            service_rating=data.service_rating,
            ambience_rating=data.ambience_rating,
            overall_rating=data.overall_rating,
            comment=data.comment,
            is_public=data.is_public,
        )
        self.db.add(feedback)
        self.db.commit()
        self.db.refresh(feedback)
        return feedback

    def get_summary(self) -> dict:
        """Average ratings across all feedback."""
        result = self.db.query(
            func.avg(CustomerFeedback.overall_rating).label("avg_overall"),
            func.avg(CustomerFeedback.food_rating).label("avg_food"),
            func.avg(CustomerFeedback.service_rating).label("avg_service"),
            func.avg(CustomerFeedback.ambience_rating).label("avg_ambience"),
            func.count(CustomerFeedback.id).label("total"),
        ).first()

        def _fmt(v) -> Optional[float]:
            return round(float(v), 2) if v else None

        return {
            "total_reviews":    result.total or 0,
            "avg_overall":      _fmt(result.avg_overall),
            "avg_food":         _fmt(result.avg_food),
            "avg_service":      _fmt(result.avg_service),
            "avg_ambience":     _fmt(result.avg_ambience),
        }