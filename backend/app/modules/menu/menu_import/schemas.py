# app/modules/menu_import/schemas.py

from typing import List, Dict, Optional, Any
from pydantic import BaseModel


class ImportIssue(BaseModel):
    type:     str
    message:  str
    severity: str  # "high" | "medium" | "low"


class ImportDraft(BaseModel):
    categories: List[Dict[str, Any]]
    items:      List[Dict[str, Any]]
    issues:     List[ImportIssue]


class ImportPublishRequest(BaseModel):
    """
    Sent by the user after reviewing the draft.
    They may have edited items before confirming.
    """
    items: List[Dict[str, Any]]