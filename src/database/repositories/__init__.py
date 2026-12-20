
"""Database repository registry."""

from src.database.repositories.tenant_repository import TenantRepository
from src.database.repositories.user_repository import UserRepository

__all__ = [
    "TenantRepository",
    "UserRepository",
]
