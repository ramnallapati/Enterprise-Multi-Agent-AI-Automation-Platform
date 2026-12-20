"""Tenant administration endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.api.dependencies.auth import get_current_user
from src.api.dependencies.permissions import require_permission
from src.core.permissions import Permission
from src.database.models import User
from src.database.session import get_db
from src.schemas.tenant_management import (
    TenantResponse,
    TenantUpdateRequest,
)
from src.services.tenant_management_service import (
    TenantManagementService,
)


router = APIRouter(
    prefix="/tenants",
    tags=["Tenant Management"],
)


@router.get(
    "/me",
    response_model=TenantResponse,
)
def get_current_tenant(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get the tenant associated with the current user."""

    try:
        return TenantManagementService(db).get_tenant(
            current_user.tenant_id
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/me",
    response_model=TenantResponse,
)
def update_current_tenant(
    request: TenantUpdateRequest,
    current_user: User = Depends(
        require_permission(Permission.UPDATE_TENANT)
    ),
    db: Session = Depends(get_db),
):
    """Update the authenticated tenant's display name."""

    try:
        return TenantManagementService(db).update_tenant(
            tenant_id=current_user.tenant_id,
            name=request.name,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc