"""Tests for the unified integration service."""

from unittest.mock import Mock

from src.integrations.service import IntegrationService


def test_register_and_list_integrations():
    service = IntegrationService()

    service.register_external_api(
        Mock()
    )

    integrations = service.list_integrations()

    assert len(integrations) == 1
    assert integrations[0]["name"] == "external_api"


def test_call_external_api():
    service = IntegrationService()

    client = Mock()
    client.request.return_value = {
        "result": "success"
    }

    service.register_external_api(client)

    result = service.call_external_api(
        method="GET",
        path="/users",
    )

    assert result.success is True
    assert result.integration == "external_api"
    assert result.data["result"] == "success"


def test_send_email():
    service = IntegrationService()

    email_client = Mock()
    email_client.send_email.return_value = {
        "status": "sent"
    }

    service.register_email(email_client)

    result = service.send_email(
        recipients=["employee@example.com"],
        subject="Test",
        body="Integration test",
    )

    assert result.success is True
    assert result.data["status"] == "sent"


def test_database_query():
    service = IntegrationService()

    database = Mock()
    database.execute_query.return_value = {
        "rows": [{"id": 1}],
        "row_count": 1,
        "truncated": False,
    }

    service.register_database(database)

    result = service.execute_database_query(
        query="SELECT * FROM employees"
    )

    assert result.success is True
    assert result.data["row_count"] == 1


def test_health_check():
    service = IntegrationService()

    database = Mock()
    database.health_check.return_value = True

    service.register_database(database)

    result = service.health_check()

    assert result["database"]["healthy"] is True