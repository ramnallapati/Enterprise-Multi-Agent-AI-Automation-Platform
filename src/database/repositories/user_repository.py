
"""Repository for user database operations."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models.user import User


class UserRepository:
    """Handles user persistence operations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        tenant_id: uuid.UUID,
        email: str,
        full_name: str,
        hashed_password: str | None = None,
    ) -> User:
        """Create a user inside a tenant."""

        user = User(
            tenant_id=tenant_id,
            email=email.strip().lower(),
            full_name=full_name.strip(),
            hashed_password=hashed_password,
        )

        self.db.add(user)
        self.db.flush()
        self.db.refresh(user)

        return user

    def get_by_id(
        self,
        user_id: uuid.UUID,
    ) -> User | None:
        """Retrieve a user by UUID."""

        return self.db.get(User, user_id)

    def get_by_email(
        self,
        tenant_id: uuid.UUID,
        email: str,
    ) -> User | None:
        """Retrieve a user within a specific tenant."""

        statement = select(User).where(
            User.tenant_id == tenant_id,
            User.email == email.strip().lower(),
        )

        return self.db.scalar(statement)

    def list_by_tenant(
        self,
        tenant_id: uuid.UUID,
        limit: int = 100,
        offset: int = 0,
    ) -> list[User]:
        """List users belonging to a specific tenant."""

        if limit < 1 or limit > 500:
            raise ValueError("Limit must be between 1 and 500")

        if offset < 0:
            raise ValueError("Offset cannot be negative")

        statement = (
            select(User)
            .where(User.tenant_id == tenant_id)
            .order_by(User.created_at.desc())
            .limit(limit)
            .offset(offset)
        )

        return list(self.db.scalars(statement).all())

    def update_status(
        self,
        user: User,
        is_active: bool,
    ) -> User:
        """Activate or deactivate a user."""

        user.is_active = is_active

        self.db.flush()
        self.db.refresh(user)

        return user

    def delete(self, user: User) -> None:
        """Delete a user."""

        self.db.delete(user)
        self.db.flush()
