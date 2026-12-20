
"""Repository for tenant database operations."""

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models.tenant import Tenant


class TenantRepository:
    """Handles tenant persistence operations."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        name: str,
        slug: str,
    ) -> Tenant:
        """Create a new tenant."""

        tenant = Tenant(
            name=name.strip(),
            slug=slug.strip().lower(),
        )

        self.db.add(tenant)
        self.db.flush()
        self.db.refresh(tenant)

        return tenant

    def get_by_id(
        self,
        tenant_id: uuid.UUID,
    ) -> Tenant | None:
        """Retrieve a tenant by its UUID."""

        return self.db.get(Tenant, tenant_id)

    def get_by_slug(
        self,
        slug: str,
    ) -> Tenant | None:
        """Retrieve a tenant by its slug."""

        statement = select(Tenant).where(
            Tenant.slug == slug.strip().lower()
        )

        return self.db.scalar(statement)

    def list_all(
        self,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Tenant]:
        """Return paginated tenants."""

        if limit < 1 or limit > 500:
            raise ValueError("Limit must be between 1 and 500")

        if offset < 0:
            raise ValueError("Offset cannot be negative")

        statement = (
            select(Tenant)
            .order_by(Tenant.created_at.desc())
            .limit(limit)
            .offset(offset)
        )

        return list(self.db.scalars(statement).all())

    def update_status(
        self,
        tenant: Tenant,
        is_active: bool,
    ) -> Tenant:
        """Activate or deactivate a tenant."""

        tenant.is_active = is_active

        self.db.flush()
        self.db.refresh(tenant)

        return tenant

    def delete(self, tenant: Tenant) -> None:
        """Delete a tenant and its associated users."""

        self.db.delete(tenant)
        self.db.flush()
