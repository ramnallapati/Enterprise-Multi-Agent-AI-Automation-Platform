"""Centralized role-based access control policies."""

from enum import StrEnum


class Role(StrEnum):
    EMPLOYEE = "employee"
    HR_MANAGER = "hr_manager"
    ADMIN = "admin"


class Permission(StrEnum):
    READ_OWN_PROFILE = "read_own_profile"
    READ_EMPLOYEE_DIRECTORY = "read_employee_directory"
    MANAGE_EMPLOYEES = "manage_employees"
    MANAGE_ROLES = "manage_roles"
    READ_TENANT = "read_tenant"
    UPDATE_TENANT = "update_tenant"


ROLE_PERMISSIONS: dict[Role, set[Permission]] = {
    Role.EMPLOYEE: {
        Permission.READ_OWN_PROFILE,
        Permission.READ_TENANT,
    },
    Role.HR_MANAGER: {
        Permission.READ_OWN_PROFILE,
        Permission.READ_EMPLOYEE_DIRECTORY,
        Permission.READ_TENANT,
    },
    Role.ADMIN: {
        Permission.READ_OWN_PROFILE,
        Permission.READ_EMPLOYEE_DIRECTORY,
        Permission.MANAGE_EMPLOYEES,
        Permission.MANAGE_ROLES,
        Permission.READ_TENANT,
        Permission.UPDATE_TENANT,
    },
}


def has_permission(role: str, permission: Permission) -> bool:
    """Check whether a role has a specific permission."""

    try:
        normalized_role = Role(role)
    except ValueError:
        return False

    return permission in ROLE_PERMISSIONS.get(normalized_role, set())


def get_role_permissions(role: str) -> list[str]:
    """Return all permissions assigned to a role."""

    try:
        normalized_role = Role(role)
    except ValueError:
        return []

    return sorted(
        permission.value
        for permission in ROLE_PERMISSIONS.get(normalized_role, set())
    )