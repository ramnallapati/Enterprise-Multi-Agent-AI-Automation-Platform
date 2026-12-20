"""Monitoring service."""

from datetime import datetime, timezone
from typing import Any

from src.monitoring.health import check_redis_health


class MonitoringService:
    """Collect application health information."""

    @staticmethod
    def get_liveness() -> dict[str, Any]:
        """Return whether the API process is running."""

        return {
            "status": "alive",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    @staticmethod
    async def get_readiness() -> dict[str, Any]:
        """Return application readiness and dependency health."""

        redis_health = await check_redis_health()

        dependencies = {
            "redis": redis_health,
        }

        # Redis is optional only when it has not been configured.
        # When configured, an unavailable Redis server makes the
        # application unready because background jobs depend on it.
        redis_ready = redis_health["status"] in {
            "healthy",
            "not_configured",
        }

        return {
            "status": "ready" if redis_ready else "not_ready",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "dependencies": dependencies,
        }