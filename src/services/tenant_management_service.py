"""Business logic for tenant administration."""

from uuid import UUID

from sqlalchemy.orm import Session

from src.database.models import Tenant


class TenantManagementService:
    """Manage the authenticated tenant."""

    def __init__(self, db: Session):
        self.db = db

    def get_tenant(self, tenant_id: UUID) -> Tenant:
        """Retrieve a tenant by its authenticated tenant ID."""

        tenant = self.db.get(Tenant, tenant_id)

        if tenant is None:
            raise LookupError("Tenant not found.")

        return tenant

    def update_tenant(
        self,
        tenant_id: UUID,
        name: str,
    ) -> Tenant:
        """Update the tenant's display name."""

        tenant = self.get_tenant(tenant_id)

        tenant.name = name.strip()

        self.db.commit()
        self.db.refresh(tenant)

        return tenant