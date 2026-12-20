"""Integration tests for enterprise integration API routes."""

from types import SimpleNamespace
from unittest.mock import Mock

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.dependencies.auth import get_current_user
from src.api.routes.integrations import (
    get_integration_service,
    router,
)
from src.integrations.service import IntegrationService


def create_test_client():
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    app.dependency_overrides[get_current_user] = lambda: (
        SimpleNamespace(
            id="test-user",
            tenant_id="test-tenant",
        )
    )

    service = IntegrationService()

    api_client = Mock()
    api_client.request.return_value = {
        "status": "ok"
    }
    service.register_external_api(api_client)

    email_client = Mock()
    email_client.send_email.return_value = {
        "status": "sent"
    }
    service.register_email(email_client)

    database = Mock()
    database.execute_query.return_value = {
        "rows": [{"id": 1}],
        "row_count": 1,
        "truncated": False,
    }
    database.health_check.return_value = True
    service.register_database(database)

    app.dependency_overrides[get_integration_service] = (
        lambda: service
    )

    return TestClient(app), service


def test_list_integrations_api():
    client, _ = create_test_client()

    response = client.get("/api/v1/integrations/")

    assert response.status_code == 200
    assert len(response.json()["integrations"]) == 3


def test_external_api_endpoint():
    client, service = create_test_client()

    response = client.post(
        "/api/v1/integrations/external-api",
        json={
            "method": "GET",
            "path": "/users",
        },
    )

    assert response.status_code == 200
    assert response.json()["success"] is True

    provider = service.registry.get("external_api")
    provider.request.assert_called_once()


def test_email_endpoint():
    client, service = create_test_client()

    response = client.post(
        "/api/v1/integrations/email/send",
        json={
            "recipients": ["employee@example.com"],
            "subject": "Integration test",
            "body": "Testing email integration.",
        },
    )

    assert response.status_code == 202
    assert response.json()["success"] is True

    provider = service.registry.get("email")
    provider.send_email.assert_called_once()


def test_database_query_endpoint():
    client, service = create_test_client()

    response = client.post(
        "/api/v1/integrations/database/query",
        json={
            "query": "SELECT * FROM employees",
            "parameters": {},
        },
    )

    assert response.status_code == 200
    assert response.json()["data"]["row_count"] == 1

    provider = service.registry.get("database")
    provider.execute_query.assert_called_once()