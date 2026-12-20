"""Integration tests for authentication API."""

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.core.auth_config import get_auth_settings
from src.database.base import Base
from src.database.models import RefreshToken, Tenant, User
from src.database.session import get_db
from src.main import app


@pytest.fixture
def client(monkeypatch):
    """Create an isolated SQLite database for each test."""

    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "integration-test-secret-key-at-least-32-characters",
    )
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")

    get_auth_settings.cache_clear()

    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(test_engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        with Session(test_engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()
    get_auth_settings.cache_clear()


def register_user(client):
    """Register a tenant and its first admin user."""

    response = client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": "Acme Corporation",
            "tenant_slug": "acme-corporation",
            "email": "admin@example.com",
            "full_name": "Acme Admin",
            "password": "StrongPassword123!",
        },
    )

    return response


def test_register_user(client):
    response = register_user(client)

    assert response.status_code == 201

    data = response.json()

    assert data["access_token"]
    assert data["refresh_token"]
    assert data["token_type"] == "bearer"
    assert data["user"]["role"] == "admin"


def test_duplicate_tenant_registration(client):
    first = register_user(client)
    second = register_user(client)

    assert first.status_code == 201
    assert second.status_code == 409


def test_login_success(client):
    register_user(client)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "tenant_slug": "acme-corporation",
            "email": "admin@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_login_wrong_password(client):
    register_user(client)

    response = client.post(
        "/api/v1/auth/login",
        json={
            "tenant_slug": "acme-corporation",
            "email": "admin@example.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_get_current_user(client):
    registration = register_user(client)
    access_token = registration.json()["access_token"]

    response = client.get(
        "/api/v1/auth/me",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    )

    assert response.status_code == 200
    assert response.json()["email"] == "admin@example.com"
    assert response.json()["role"] == "admin"


def test_me_requires_authentication(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_admin_endpoint(client):
    registration = register_user(client)
    access_token = registration.json()["access_token"]

    response = client.get(
        "/api/v1/auth/admin-check",
        headers={
            "Authorization": f"Bearer {access_token}"
        },
    )

    assert response.status_code == 200


def test_refresh_token_rotation(client):
    registration = register_user(client)
    old_refresh_token = registration.json()["refresh_token"]

    response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert response.status_code == 200

    new_refresh_token = response.json()["refresh_token"]

    assert new_refresh_token != old_refresh_token

    # The old token must no longer work.
    second_attempt = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": old_refresh_token},
    )

    assert second_attempt.status_code == 401


def test_logout_revokes_refresh_token(client):
    registration = register_user(client)
    refresh_token = registration.json()["refresh_token"]

    logout_response = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": refresh_token},
    )

    assert logout_response.status_code == 200

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )

    assert refresh_response.status_code == 401