# app/core/dependencies.py

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import TokenInvalidError, TokenExpiredError, verify_token

# ── Type Aliases ──────────────────────────────────────────────────────────────

DbSession = Annotated[Session, Depends(get_db)]

# ── Auth Scheme ───────────────────────────────────────────────────────────────

bearer_scheme = HTTPBearer(auto_error=False)


# ── Authenticated Staff Dependency ────────────────────────────────────────────

class AuthenticatedStaff:
    """
    Represents a verified, authenticated staff member extracted from JWT.
    This is injected into route handlers — not a DB model.
    """
    def __init__(self, staff_id: UUID, role: str):
        self.staff_id = staff_id
        self.role = role


def get_current_staff(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None,
        Depends(bearer_scheme)
    ],
) -> AuthenticatedStaff:
    """
    Extracts and validates the JWT from the Authorization header.
    Raises 401 if missing or invalid.
    Raises 403 if token is expired (client should refresh).
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization header missing",
        )

    try:
        payload = verify_token(credentials.credentials, expected_type="access")
    except TokenExpiredError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token has expired. Please refresh.",
        )
    except TokenInvalidError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or malformed token",
        )

    try:
        staff_id = UUID(payload.sub)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token subject is not a valid UUID",
        )

    return AuthenticatedStaff(staff_id=staff_id, role=payload.role)


# ── Role-Based Guards ─────────────────────────────────────────────────────────

def _require_role(*allowed_roles: str):
    """
    Factory that returns a dependency enforcing one of the allowed roles.
    """
    def guard(
        current_staff: Annotated[AuthenticatedStaff, Depends(get_current_staff)]
    ) -> AuthenticatedStaff:
        if current_staff.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {list(allowed_roles)}",
            )
        return current_staff
    return guard


require_admin    = _require_role("admin")
require_manager  = _require_role("admin", "manager")
require_cashier  = _require_role("admin", "manager", "cashier")
require_kitchen  = _require_role("admin", "manager", "kitchen")
require_any_staff = _require_role("admin", "manager", "cashier", "kitchen", "waiter")

# ── Type Aliases for Route Signatures ─────────────────────────────────────────

CurrentStaff    = Annotated[AuthenticatedStaff, Depends(get_current_staff)]
AdminOnly       = Annotated[AuthenticatedStaff, Depends(require_admin)]
ManagerOrAbove  = Annotated[AuthenticatedStaff, Depends(require_manager)]
CashierOrAbove  = Annotated[AuthenticatedStaff, Depends(require_cashier)]
AnyStaff        = Annotated[AuthenticatedStaff, Depends(require_any_staff)]