"""JWT creation and validation."""

import hashlib
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from jwt import InvalidTokenError

from src.core.auth_config import get_auth_settings


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def hash_refresh_token(token: str) -> str:
    """Hash a refresh token before storing it in the database."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(
    user_id: str,
    tenant_id: str,
    role: str,
) -> str:
    """Create a short-lived access token."""
    settings = get_auth_settings()
    now = _utc_now()

    payload = {
        "sub": user_id,
        "tenant_id": tenant_id,
        "role": role,
        "type": "access",
        "jti": str(uuid4()),
        "iat": now,
        "exp": now + timedelta(
            minutes=settings.access_token_expire_minutes
        ),
    }

    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(
    user_id: str,
    tenant_id: str,
) -> tuple[str, datetime]:
    """Create a refresh token and return its expiration time."""
    settings = get_auth_settings()
    now = _utc_now()
    expires_at = now + timedelta(
        days=settings.refresh_token_expire_days
    )

    payload = {
        "sub": user_id,
        "tenant_id": tenant_id,
        "type": "refresh",
        "jti": str(uuid4()),
        "iat": now,
        "exp": expires_at,
    }

    token = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    return token, expires_at


def decode_token(token: str, expected_type: str) -> dict:
    """Decode and validate a JWT."""
    settings = get_auth_settings()

    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "iat", "sub", "jti"]},
        )
    except InvalidTokenError as exc:
        raise ValueError("Invalid or expired token.") from exc

    if payload.get("type") != expected_type:
        raise ValueError("Incorrect token type.")

    if not payload.get("tenant_id"):
        raise ValueError("Token is missing tenant information.")

    return payload