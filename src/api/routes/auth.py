"""Authentication API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.api.dependencies.auth import (
    get_current_user,
    require_admin,
)
from src.database.models import User
from src.database.session import get_db
from src.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from src.services.auth_service import AuthService


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"],
)


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    request: RegisterRequest,
    db: Session = Depends(get_db),
):
    """Register a new tenant and its first administrator."""

    try:
        return AuthService(db).register(request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post(
    "/login",
    response_model=TokenResponse,
)
def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
):
    """Authenticate a user and issue JWT tokens."""

    try:
        return AuthService(db).login(request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


@router.post(
    "/refresh",
    response_model=TokenResponse,
)
def refresh(
    request: RefreshRequest,
    db: Session = Depends(get_db),
):
    """Rotate the refresh token and issue a new token pair."""

    try:
        return AuthService(db).refresh(request.refresh_token)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
        ) from exc


@router.post(
    "/logout",
    response_model=MessageResponse,
)
def logout(
    request: LogoutRequest,
    db: Session = Depends(get_db),
):
    """Revoke a refresh token."""

    AuthService(db).logout(request.refresh_token)

    return MessageResponse(
        message="Logout completed."
    )


@router.get(
    "/me",
    response_model=UserResponse,
)
def get_me(
    current_user: User = Depends(get_current_user),
):
    """Return the currently authenticated user."""

    return UserResponse(
        id=str(current_user.id),
        tenant_id=str(current_user.tenant_id),
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role,
        is_active=current_user.is_active,
    )


@router.get(
    "/admin-check",
    response_model=MessageResponse,
)
def admin_check(
    current_user: User = Depends(require_admin),
):
    """Example endpoint restricted to tenant administrators."""

    return MessageResponse(
        message=f"Welcome, {current_user.full_name}. Admin access granted."
    )