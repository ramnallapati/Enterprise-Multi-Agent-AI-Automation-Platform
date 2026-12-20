"""Tests for the integration registry."""

import pytest

from src.integrations.exceptions import IntegrationError
from src.integrations.registry import IntegrationRegistry


def test_register_integration():
    registry = IntegrationRegistry()
    provider = object()

    registry.register(
        "external_api",
        provider,
        category="api",
        description="External API",
    )

    assert registry.get("external_api") is provider


def test_duplicate_registration_is_rejected():
    registry = IntegrationRegistry()

    registry.register(
        "email",
        object(),
        category="communication",
        description="Email",
    )

    with pytest.raises(ValueError):
        registry.register(
            "email",
            object(),
            category="communication",
            description="Duplicate email",
        )


def test_missing_integration():
    registry = IntegrationRegistry()

    with pytest.raises(IntegrationError):
        registry.get("missing")


def test_disabled_integration():
    registry = IntegrationRegistry()

    registry.register(
        "database",
        object(),
        category="database",
        description="Database",
        enabled=False,
    )

    with pytest.raises(IntegrationError):
        registry.get("database")


def test_list_integrations():
    registry = IntegrationRegistry()

    registry.register(
        "email",
        object(),
        category="communication",
        description="SMTP email",
    )

    integrations = registry.list_integrations()

    assert len(integrations) == 1
    assert integrations[0]["name"] == "email"
    assert integrations[0]["enabled"] is True