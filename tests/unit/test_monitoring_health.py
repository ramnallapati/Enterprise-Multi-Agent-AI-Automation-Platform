"""Tests for application health checks."""

from unittest.mock import patch

import pytest

from src.monitoring.health import check_redis_health


@pytest.mark.asyncio
async def test_redis_health_not_configured(monkeypatch):
    monkeypatch.delenv("CELERY_BROKER_URL", raising=False)
    monkeypatch.delenv("REDIS_URL", raising=False)

    result = await check_redis_health()

    assert result["status"] == "not_configured"


@pytest.mark.asyncio
async def test_redis_health_success(monkeypatch):
    monkeypatch.setenv(
        "REDIS_URL",
        "redis://localhost:6379/0",
    )

    with patch(
        "src.monitoring.health.redis.Redis.from_url"
    ) as mock_redis:
        mock_client = mock_redis.return_value
        mock_client.ping.return_value = True

        result = await check_redis_health()

    assert result["status"] == "healthy"
    mock_client.close.assert_called_once()


@pytest.mark.asyncio
async def test_redis_health_failure(monkeypatch):
    monkeypatch.setenv(
        "REDIS_URL",
        "redis://localhost:6379/0",
    )

    with patch(
        "src.monitoring.health.redis.Redis.from_url"
    ) as mock_redis:
        mock_redis.side_effect = ConnectionError(
            "Redis connection failed"
        )

        result = await check_redis_health()

    assert result["status"] == "unhealthy"