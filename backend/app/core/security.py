# app/core/security.py

from datetime import datetime, timedelta, timezone
from dataclasses import dataclass
from typing import Optional

import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from passlib.context import CryptContext

from app.core.config import settings


# ── Password Hashing ──────────────────────────────────────────────────────────

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


# ── Token Payload ─────────────────────────────────────────────────────────────

@dataclass
class TokenPayload:
    sub: str          # Subject — typically staff/user UUID as string
    role: str         # Role — used for RBAC
    token_type: str   # "access" or "refresh"
    exp: datetime


# ── Token Creation ────────────────────────────────────────────────────────────

def create_access_token(subject: str, role: str) -> str:
    """
    Create a short-lived JWT access token.
    subject: UUID of the authenticated user (as string)
    role: role string for RBAC enforcement
    """
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {
        "sub": subject,
        "role": role,
        "token_type": "access",
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(subject: str, role: str) -> str:
    """
    Create a long-lived JWT refresh token.
    """
    expire = datetime.now(timezone.utc) + timedelta(
        days=settings.REFRESH_TOKEN_EXPIRE_DAYS
    )
    payload = {
        "sub": subject,
        "role": role,
        "token_type": "refresh",
        "exp": expire,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# ── Token Verification ────────────────────────────────────────────────────────

class TokenExpiredError(Exception):
    pass


class TokenInvalidError(Exception):
    pass


def verify_token(token: str, expected_type: str = "access") -> TokenPayload:
    """
    Decode and validate a JWT token.

    Raises:
        TokenExpiredError: if the token has expired
        TokenInvalidError: if the token is malformed, has wrong type,
                           or fails signature verification
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
    except ExpiredSignatureError:
        raise TokenExpiredError("Token has expired")
    except InvalidTokenError as e:
        raise TokenInvalidError(f"Invalid token: {e}")

    token_type = payload.get("token_type")
    if token_type != expected_type:
        raise TokenInvalidError(
            f"Expected token type '{expected_type}', got '{token_type}'"
        )

    return TokenPayload(
        sub=payload["sub"],
        role=payload["role"],
        token_type=payload["token_type"],
        exp=datetime.fromtimestamp(payload["exp"], tz=timezone.utc),
    )