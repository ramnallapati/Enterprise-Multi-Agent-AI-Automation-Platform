"""Authentication business logic."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.core.auth_config import get_auth_settings
from src.core.password import hash_password, verify_password
from src.core.tokens import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_refresh_token,
)
from src.database.models import RefreshToken, Tenant, User
from src.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)


class AuthService:
    """Handle registration, login, refresh, and logout."""

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _to_utc(value: datetime) -> datetime:
        """Normalize database timestamps to timezone-aware UTC."""
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def _create_token_response(self, user: User) -> TokenResponse:
        """Create an access token and a persisted refresh token."""

        settings = get_auth_settings()

        access_token = create_access_token(
            user_id=str(user.id),
            tenant_id=str(user.tenant_id),
            role=user.role,
        )

        refresh_token, expires_at = create_refresh_token(
            user_id=str(user.id),
            tenant_id=str(user.tenant_id),
        )

        stored_token = RefreshToken(
            user_id=user.id,
            token_hash=hash_refresh_token(refresh_token),
            expires_at=expires_at,
        )

        self.db.add(stored_token)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=settings.access_token_expire_minutes * 60,
            user=UserResponse(
                id=str(user.id),
                tenant_id=str(user.tenant_id),
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                is_active=user.is_active,
            ),
        )

    def register(self, data: RegisterRequest) -> TokenResponse:
        """Create a tenant and its first administrator."""

        slug = data.tenant_slug.strip().lower()
        email = str(data.email).strip().lower()

        existing_tenant = self.db.scalar(
            select(Tenant).where(Tenant.slug == slug)
        )

        if existing_tenant:
            raise ValueError("Tenant slug is already registered.")

        tenant = Tenant(
            name=data.tenant_name.strip(),
            slug=slug,
        )

        try:
            self.db.add(tenant)
            self.db.flush()

            user = User(
                tenant_id=tenant.id,
                email=email,
                full_name=data.full_name.strip(),
                hashed_password=hash_password(data.password),
                role="admin",
                is_active=True,
            )

            self.db.add(user)
            self.db.flush()

            response = self._create_token_response(user)
            self.db.commit()

            return response

        except IntegrityError as exc:
            self.db.rollback()
            raise ValueError(
                "Tenant or user already exists."
            ) from exc
        except Exception:
            self.db.rollback()
            raise

    def login(self, data: LoginRequest) -> TokenResponse:
        """Authenticate a user within a tenant."""

        tenant = self.db.scalar(
            select(Tenant).where(
                Tenant.slug == data.tenant_slug.strip().lower()
            )
        )

        if tenant is None or not tenant.is_active:
            raise ValueError("Invalid tenant or credentials.")

        user = self.db.scalar(
            select(User).where(
                User.tenant_id == tenant.id,
                User.email == str(data.email).strip().lower(),
            )
        )

        if (
            user is None
            or not user.is_active
            or not user.hashed_password
            or not verify_password(
                data.password,
                user.hashed_password,
            )
        ):
            raise ValueError("Invalid tenant or credentials.")

        try:
            response = self._create_token_response(user)
            self.db.commit()
            return response
        except Exception:
            self.db.rollback()
            raise

    def refresh(self, raw_token: str) -> TokenResponse:
        """Rotate a refresh token and issue a new token pair."""

        try:
            payload = decode_token(raw_token, expected_type="refresh")
            user_id = UUID(payload["sub"])
            tenant_id = UUID(payload["tenant_id"])
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError("Invalid refresh token.") from exc

        token_hash = hash_refresh_token(raw_token)

        stored_token = self.db.scalar(
            select(RefreshToken)
            .where(
                RefreshToken.token_hash == token_hash,
                RefreshToken.revoked_at.is_(None),
            )
            .with_for_update()
        )

        now = datetime.now(timezone.utc)

        if (
            stored_token is None
            or self._to_utc(stored_token.expires_at) <= now
        ):
            raise ValueError("Refresh token is expired or revoked.")

        user = self.db.scalar(
            select(User).where(
                User.id == user_id,
                User.tenant_id == tenant_id,
            )
        )

        tenant = self.db.get(Tenant, tenant_id)

        if (
            user is None
            or tenant is None
            or not user.is_active
            or not tenant.is_active
        ):
            raise ValueError("Account is inactive or unavailable.")

        try:
            stored_token.revoked_at = now
            response = self._create_token_response(user)
            self.db.commit()
            return response
        except Exception:
            self.db.rollback()
            raise

    def logout(self, raw_token: str) -> None:
        """Revoke a refresh token."""

        try:
            decode_token(raw_token, expected_type="refresh")
        except ValueError:
            return

        stored_token = self.db.scalar(
            select(RefreshToken).where(
                RefreshToken.token_hash == hash_refresh_token(raw_token),
                RefreshToken.revoked_at.is_(None),
            )
        )

        if stored_token:
            stored_token.revoked_at = datetime.now(timezone.utc)
            self.db.commit()