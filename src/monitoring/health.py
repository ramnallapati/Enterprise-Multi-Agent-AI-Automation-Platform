"""Application health checks."""

import asyncio
import logging
import os
from typing import Any

import redis

logger = logging.getLogger(__name__)


async def check_redis_health() -> dict[str, Any]:
    """Check whether the configured Redis server is reachable."""

    redis_url = (
        os.getenv("CELERY_BROKER_URL")
        or os.getenv("REDIS_URL")
    )

    if not redis_url:
        return {
            "status": "not_configured",
            "message": "Redis connection URL is not configured.",
        }

    def ping_redis() -> bool:
        client = redis.Redis.from_url(
            redis_url,
            socket_connect_timeout=3,
            socket_timeout=3,
            decode_responses=True,
        )

        try:
            return bool(client.ping())
        finally:
            client.close()

    try:
        is_available = await asyncio.to_thread(ping_redis)

        if is_available:
            return {"status": "healthy"}

        return {
            "status": "unhealthy",
            "message": "Redis ping returned an unsuccessful response.",
        }

    except Exception:
        logger.exception("Redis health check failed")
        return {
            "status": "unhealthy",
            "message": "Redis is not reachable.",
        }