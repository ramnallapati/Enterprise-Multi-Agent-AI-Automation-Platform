"""Tenant-scoped user-management endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.api.dependencies.auth import get_current_user, require_admin
from src.api.dependencies.permissions import require_permission
from src.core.permissions import Permission
from src.database.models import User
from src.database.session import get_db
from src.schemas.auth import UserResponse
from src.schemas.user_management import (
    ManagedUserResponse,
    UserDeleteResponse,
    UserListResponse,
    UserStatusResponse,
    UserUpdateRequest,
)
from src.services.user_management_service import UserManagementService


router = APIRouter(
    prefix="/users",
    tags=["User Management"],
)


@router.get(
    "",
    response_model=UserListResponse,
)
def list_users(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(
        require_permission(Permission.READ_EMPLOYEE_DIRECTORY)
    ),
    db: Session = Depends(get_db),
):
    """List users belonging to the authenticated tenant."""

    try:
        users, total = UserManagementService(db).list_users(
            tenant_id=current_user.tenant_id,
            requester_role=current_user.role,
            limit=limit,
            offset=offset,
        )

        return UserListResponse(
            items=[
                ManagedUserResponse(
                    id=str(user.id),
                    tenant_id=str(user.tenant_id),
                    email=user.email,
                    full_name=user.full_name,
                    role=user.role,
                    is_active=user.is_active,
                )
                for user in users
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.get(
    "/{user_id}",
    response_model=ManagedUserResponse,
)
def get_user(
    user_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Retrieve a user within the administrator's tenant."""

    try:
        user = UserManagementService(db).get_user(
            user_id=user_id,
            tenant_id=current_user.tenant_id,
        )

        return ManagedUserResponse(
            id=str(user.id),
            tenant_id=str(user.tenant_id),
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{user_id}",
    response_model=ManagedUserResponse,
)
def update_user(
    user_id: UUID,
    request: UserUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Update a user within the administrator's tenant."""

    try:
        user = UserManagementService(db).update_user(
            user_id=user_id,
            tenant_id=current_user.tenant_id,
            requester_id=current_user.id,
            updates=request.model_dump(exclude_unset=True),
        )

        return ManagedUserResponse(
            id=str(user.id),
            tenant_id=str(user.tenant_id),
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_active=user.is_active,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{user_id}/deactivate",
    response_model=UserStatusResponse,
)
def deactivate_user(
    user_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Deactivate a user account."""

    try:
        user = UserManagementService(db).deactivate_user(
            user_id=user_id,
            tenant_id=current_user.tenant_id,
            requester_id=current_user.id,
        )

        return UserStatusResponse(
            user_id=str(user.id),
            is_active=user.is_active,
            message="User account deactivated.",
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{user_id}",
    response_model=UserDeleteResponse,
)
def delete_user(
    user_id: UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Permanently delete a tenant-scoped user."""

    try:
        UserManagementService(db).delete_user(
            user_id=user_id,
            tenant_id=current_user.tenant_id,
            requester_id=current_user.id,
        )

        return UserDeleteResponse(
            user_id=str(user_id),
            message="User deleted successfully.",
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    except PermissionError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc