"""Tests for centralized RBAC policies."""

from src.core.permissions import (
    Permission,
    Role,
    get_role_permissions,
    has_permission,
)


def test_employee_can_read_own_profile():
    assert has_permission(
        Role.EMPLOYEE,
        Permission.READ_OWN_PROFILE,
    )


def test_employee_cannot_manage_employees():
    assert not has_permission(
        Role.EMPLOYEE,
        Permission.MANAGE_EMPLOYEES,
    )


def test_hr_manager_can_read_directory():
    assert has_permission(
        Role.HR_MANAGER,
        Permission.READ_EMPLOYEE_DIRECTORY,
    )


def test_hr_manager_cannot_manage_roles():
    assert not has_permission(
        Role.HR_MANAGER,
        Permission.MANAGE_ROLES,
    )


def test_admin_can_manage_employees():
    assert has_permission(
        Role.ADMIN,
        Permission.MANAGE_EMPLOYEES,
    )


def test_admin_can_update_tenant():
    assert has_permission(
        Role.ADMIN,
        Permission.UPDATE_TENANT,
    )


def test_unknown_role_has_no_permissions():
    assert not has_permission(
        "unknown",
        Permission.MANAGE_EMPLOYEES,
    )


def test_get_role_permissions():
    permissions = get_role_permissions("admin")

    assert "manage_employees" in permissions
    assert "manage_roles" in permissions
    assert "update_tenant" in permissions


def test_unknown_role_permissions_are_empty():
    assert get_role_permissions("unknown") == []