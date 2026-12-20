"""Tests for integration data models."""

from src.integrations.models import (
    IntegrationMetadata,
    IntegrationResult,
)


def test_integration_metadata():
    metadata = IntegrationMetadata(
        name="external_api",
        category="api",
        description="External REST API",
    )

    assert metadata.name == "external_api"
    assert metadata.enabled is True


def test_integration_result():
    result = IntegrationResult(
        integration="external_api",
        success=True,
        data={"status": "ok"},
        message="Completed",
    )

    output = result.to_dict()

    assert output["integration"] == "external_api"
    assert output["success"] is True
    assert output["data"]["status"] == "ok"
    assert isinstance(output["timestamp"], str)