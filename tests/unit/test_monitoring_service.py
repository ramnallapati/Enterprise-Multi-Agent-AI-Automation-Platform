"""Tests for the monitoring service."""

from unittest.mock import AsyncMock, patch

import pytest

from src.monitoring.service import MonitoringService


def test_liveness_returns_alive():
    result = MonitoringService.get_liveness()

    assert result["status"] == "alive"
    assert "timestamp" in result


@pytest.mark.asyncio
async def test_readiness_when_redis_is_healthy():
    with patch(
        "src.monitoring.service.check_redis_health",
        new_callable=AsyncMock,
    ) as mock_health:
        mock_health.return_value = {
            "status": "healthy",
        }

        result = await MonitoringService.get_readiness()

    assert result["status"] == "ready"
    assert result["dependencies"]["redis"]["status"] == "healthy"


@pytest.mark.asyncio
async def test_readiness_when_redis_is_unhealthy():
    with patch(
        "src.monitoring.service.check_redis_health",
        new_callable=AsyncMock,
    ) as mock_health:
        mock_health.return_value = {
            "status": "unhealthy",
            "message": "Redis is not reachable.",
        }

        result = await MonitoringService.get_readiness()

    assert result["status"] == "not_ready"