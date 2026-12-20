"""Permission-based FastAPI dependencies."""

from fastapi import Depends, HTTPException, status

from src.api.dependencies.auth import get_current_user
from src.core.permissions import Permission, has_permission
from src.database.models import User


def require_permission(permission: Permission):
    """Require a specific permission for an API endpoint."""

    def permission_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if not has_permission(current_user.role, permission):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have the required permission.",
            )

        return current_user

    return permission_checker