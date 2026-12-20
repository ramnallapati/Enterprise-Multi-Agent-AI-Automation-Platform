"""JWT authentication and role-based authorization dependencies."""

from collections.abc import Callable
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.core.tokens import decode_token
from src.database.models import Tenant, User
from src.database.session import get_db


bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
    db: Session = Depends(get_db),
) -> User:
    """Validate access JWT and retrieve the active tenant user."""

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required or token is invalid.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise unauthorized

    try:
        payload = decode_token(
            credentials.credentials,
            expected_type="access",
        )

        user_id = UUID(payload["sub"])
        tenant_id = UUID(payload["tenant_id"])

    except (ValueError, KeyError, TypeError):
        raise unauthorized

    user = db.get(User, user_id)

    if (
        user is None
        or user.tenant_id != tenant_id
        or not user.is_active
    ):
        raise unauthorized

    tenant = db.get(Tenant, tenant_id)

    if tenant is None or not tenant.is_active:
        raise unauthorized

    return user


def require_roles(*allowed_roles: str) -> Callable:
    """Restrict an endpoint to specified user roles."""

    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )

        return current_user

    return role_checker


require_employee = require_roles(
    "employee",
    "hr_manager",
    "admin",
)

require_hr_manager = require_roles(
    "hr_manager",
    "admin",
)

require_admin = require_roles("admin")