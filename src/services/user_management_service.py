"""Business logic for tenant-scoped user management."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.core.permissions import Permission, has_permission
from src.core.password import hash_password
from src.database.models import User


class UserManagementService:
    """Manage users within the authenticated tenant."""

    def __init__(self, db: Session):
        self.db = db

    def _get_tenant_user(
        self,
        user_id: UUID,
        tenant_id: UUID,
    ) -> User:
        """Retrieve a user only within the requested tenant."""

        user = self.db.scalar(
            select(User).where(
                User.id == user_id,
                User.tenant_id == tenant_id,
            )
        )

        if user is None:
            raise LookupError("User not found.")

        return user

    def list_users(
        self,
        tenant_id: UUID,
        requester_role: str,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[User], int]:
        """List users in a tenant according to requester permissions."""

        if limit < 1 or limit > 100:
            raise ValueError("Limit must be between 1 and 100.")

        if offset < 0:
            raise ValueError("Offset cannot be negative.")

        if not has_permission(
            requester_role,
            Permission.READ_EMPLOYEE_DIRECTORY,
        ):
            raise PermissionError("Directory access is not permitted.")

        statement = select(User).where(
            User.tenant_id == tenant_id
        )

        # HR managers can view employee and HR-manager accounts,
        # but not administrator accounts.
        if requester_role == "hr_manager":
            statement = statement.where(User.role != "admin")

        total_statement = select(func.count()).select_from(
            statement.order_by(None).subquery()
        )

        total = self.db.scalar(total_statement) or 0

        users = list(
            self.db.scalars(
                statement
                .order_by(User.created_at.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )

        return users, total

    def get_user(
        self,
        user_id: UUID,
        tenant_id: UUID,
    ) -> User:
        """Retrieve a tenant-scoped user."""

        return self._get_tenant_user(user_id, tenant_id)

    def update_user(
        self,
        user_id: UUID,
        tenant_id: UUID,
        requester_id: UUID,
        updates: dict,
    ) -> User:
        """Update a user while enforcing administrative safeguards."""

        user = self._get_tenant_user(user_id, tenant_id)

        if user.id == requester_id:
            if "role" in updates:
                raise PermissionError(
                    "You cannot change your own administrator role."
                )

            if updates.get("is_active") is False:
                raise PermissionError(
                    "You cannot deactivate your own account."
                )

        # Existing tenant administrators cannot be modified by
        # this endpoint. A separate controlled ownership workflow
        # would be required for administrator transfers.
        if user.role == "admin" and (
            "role" in updates or "is_active" in updates
        ):
            raise PermissionError(
                "Administrator role and status cannot be changed here."
            )

        if "full_name" in updates:
            user.full_name = updates["full_name"].strip()

        if "role" in updates:
            if updates["role"] == "admin":
                raise PermissionError(
                    "Administrator privileges cannot be assigned through "
                    "user management."
                )
            user.role = updates["role"]

        if "is_active" in updates:
            if updates["is_active"] is False:
                self._ensure_another_active_admin(
                    tenant_id=tenant_id,
                    excluded_user_id=user.id,
                )
            user.is_active = updates["is_active"]

        self.db.commit()
        self.db.refresh(user)

        return user

    def _ensure_another_active_admin(
        self,
        tenant_id: UUID,
        excluded_user_id: UUID,
    ) -> None:
        """Ensure a tenant retains an active administrator."""

        other_admin = self.db.scalar(
            select(User.id).where(
                User.tenant_id == tenant_id,
                User.role == "admin",
                User.is_active.is_(True),
                User.id != excluded_user_id,
            ).limit(1)
        )

        if other_admin is None:
            raise PermissionError(
                "The last active administrator cannot be removed "
                "or deactivated."
            )

    def deactivate_user(
        self,
        user_id: UUID,
        tenant_id: UUID,
        requester_id: UUID,
    ) -> User:
        """Deactivate an account without deleting its history."""

        return self.update_user(
            user_id=user_id,
            tenant_id=tenant_id,
            requester_id=requester_id,
            updates={"is_active": False},
        )

    def delete_user(
        self,
        user_id: UUID,
        tenant_id: UUID,
        requester_id: UUID,
    ) -> None:
        """Permanently delete a tenant-scoped user."""

        user = self._get_tenant_user(user_id, tenant_id)

        if user.id == requester_id:
            raise PermissionError(
                "You cannot delete your own account."
            )

        if user.role == "admin":
            raise PermissionError(
                "Administrator accounts cannot be deleted through "
                "user management."
            )

        if user.is_active:
            self._ensure_another_active_admin(
                tenant_id=tenant_id,
                excluded_user_id=user.id,
            )

        self.db.delete(user)
        self.db.commit()