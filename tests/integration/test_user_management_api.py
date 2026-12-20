"""Integration tests for user and tenant management."""

import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.core.tokens import create_access_token
from src.core.auth_config import get_auth_settings
from src.database.base import Base
from src.database.models import Tenant, User
from src.database.session import get_db
from src.main import app


@pytest.fixture
def environment(monkeypatch):
    """Provide an isolated test database and API client."""

    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "phase-four-test-secret-key-at-least-32-characters",
    )
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")

    get_auth_settings.cache_clear()

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    def override_get_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        yield client, engine

    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
    get_auth_settings.cache_clear()


def register_admin(client):
    """Create a tenant and its first administrator."""

    response = client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": "Enterprise Company",
            "tenant_slug": "enterprise-company",
            "email": "admin@example.com",
            "full_name": "Enterprise Admin",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 201

    return response.json()


def create_employee(engine, tenant_id):
    """Insert an employee directly for integration testing."""

    with Session(engine) as db:
        employee = User(
            tenant_id=uuid.UUID(tenant_id),
            email="employee@example.com",
            full_name="Test Employee",
            hashed_password="$argon2id$test-placeholder",
            role="employee",
            is_active=True,
        )

        db.add(employee)
        db.commit()
        db.refresh(employee)

        return str(employee.id)


def auth_headers(access_token):
    return {
        "Authorization": f"Bearer {access_token}"
    }


def test_admin_can_list_tenant_users(environment):
    client, engine = environment

    admin = register_admin(client)
    create_employee(engine, admin["user"]["tenant_id"])

    response = client.get(
        "/api/v1/users",
        headers=auth_headers(admin["access_token"]),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2

def test_employee_cannot_access_user_directory(environment):
    client, engine = environment

    admin = register_admin(client)

    employee_id = create_employee(
        engine,
        admin["user"]["tenant_id"],
    )

    employee_token = create_access_token(
        user_id=employee_id,
        tenant_id=admin["user"]["tenant_id"],
        role="employee",
    )

    response = client.get(
        "/api/v1/users",
        headers=auth_headers(employee_token),
    )

    assert response.status_code == 403

def test_admin_can_update_employee(environment):
    client, engine = environment

    admin = register_admin(client)
    employee_id = create_employee(
        engine,
        admin["user"]["tenant_id"],
    )

    response = client.patch(
        f"/api/v1/users/{employee_id}",
        headers=auth_headers(admin["access_token"]),
        json={
            "full_name": "Updated Employee",
            "role": "hr_manager",
        },
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Employee"
    assert response.json()["role"] == "hr_manager"


def test_admin_cannot_promote_employee_to_admin(environment):
    client, engine = environment

    admin = register_admin(client)
    employee_id = create_employee(
        engine,
        admin["user"]["tenant_id"],
    )

    response = client.patch(
        f"/api/v1/users/{employee_id}",
        headers=auth_headers(admin["access_token"]),
        json={"role": "admin"},
    )

    assert response.status_code == 403


def test_admin_cannot_modify_own_role(environment):
    client, _ = environment

    admin = register_admin(client)
    admin_id = admin["user"]["id"]

    response = client.patch(
        f"/api/v1/users/{admin_id}",
        headers=auth_headers(admin["access_token"]),
        json={"role": "employee"},
    )

    assert response.status_code == 403


def test_admin_can_deactivate_employee(environment):
    client, engine = environment

    admin = register_admin(client)
    employee_id = create_employee(
        engine,
        admin["user"]["tenant_id"],
    )

    response = client.patch(
        f"/api/v1/users/{employee_id}/deactivate",
        headers=auth_headers(admin["access_token"]),
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False


def test_admin_cannot_deactivate_self(environment):
    client, _ = environment

    admin = register_admin(client)

    response = client.patch(
        f"/api/v1/users/{admin['user']['id']}/deactivate",
        headers=auth_headers(admin["access_token"]),
    )

    assert response.status_code == 403


def test_admin_can_delete_employee(environment):
    client, engine = environment

    admin = register_admin(client)
    employee_id = create_employee(
        engine,
        admin["user"]["tenant_id"],
    )

    response = client.delete(
        f"/api/v1/users/{employee_id}",
        headers=auth_headers(admin["access_token"]),
    )

    assert response.status_code == 200


def test_admin_cannot_delete_another_admin(environment):
    client, engine = environment

    admin = register_admin(client)

    with Session(engine) as db:
        second_admin = User(
            tenant_id=uuid.UUID(admin["user"]["tenant_id"]),
            email="second-admin@example.com",
            full_name="Second Admin",
            hashed_password="$argon2id$test-placeholder",
            role="admin",
            is_active=True,
        )

        db.add(second_admin)
        db.commit()
        db.refresh(second_admin)

        second_admin_id = str(second_admin.id)

    response = client.delete(
        f"/api/v1/users/{second_admin_id}",
        headers=auth_headers(admin["access_token"]),
    )

    assert response.status_code == 403


def test_user_from_another_tenant_is_not_visible(environment):
    client, engine = environment

    admin = register_admin(client)

    with Session(engine) as db:
        other_tenant = Tenant(
            name="Other Company",
            slug="other-company",
        )
        db.add(other_tenant)
        db.flush()

        other_user = User(
            tenant_id=other_tenant.id,
            email="other@example.com",
            full_name="Other Tenant User",
            hashed_password="$argon2id$test-placeholder",
            role="employee",
            is_active=True,
        )

        db.add(other_user)
        db.commit()
        db.refresh(other_user)

        other_user_id = str(other_user.id)

    response = client.get(
        f"/api/v1/users/{other_user_id}",
        headers=auth_headers(admin["access_token"]),
    )

    assert response.status_code == 404


def test_admin_can_read_current_tenant(environment):
    client, _ = environment

    admin = register_admin(client)

    response = client.get(
        "/api/v1/tenants/me",
        headers=auth_headers(admin["access_token"]),
    )

    assert response.status_code == 200
    assert response.json()["slug"] == "enterprise-company"


def test_admin_can_update_current_tenant(environment):
    client, _ = environment

    admin = register_admin(client)

    response = client.patch(
        "/api/v1/tenants/me",
        headers=auth_headers(admin["access_token"]),
        json={"name": "Updated Enterprise Company"},
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Updated Enterprise Company"


def test_employee_cannot_update_tenant(environment):
    client, engine = environment

    admin = register_admin(client)

    employee_id = create_employee(
        engine,
        admin["user"]["tenant_id"],
    )

    employee_token = create_access_token(
        user_id=employee_id,
        tenant_id=admin["user"]["tenant_id"],
        role="employee",
    )

    response = client.patch(
        "/api/v1/tenants/me",
        headers=auth_headers(employee_token),
        json={"name": "Unauthorized Update"},
    )

    assert response.status_code == 403

def test_invalid_user_update_is_rejected(environment):
    client, engine = environment

    admin = register_admin(client)
    employee_id = create_employee(
        engine,
        admin["user"]["tenant_id"],
    )

    response = client.patch(
        f"/api/v1/users/{employee_id}",
        headers=auth_headers(admin["access_token"]),
        json={},
    )

    assert response.status_code == 422