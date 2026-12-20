"""HTTP request monitoring middleware."""

import logging
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.monitoring.metrics import (
    API_REQUEST_COUNT,
    API_REQUEST_LATENCY,
    API_REQUESTS_IN_PROGRESS,
)

logger = logging.getLogger(__name__)


class RequestMonitoringMiddleware(BaseHTTPMiddleware):
    """Collect request count, latency, and in-progress metrics."""

    async def dispatch(self, request: Request, call_next) -> Response:
        method = request.method
        API_REQUESTS_IN_PROGRESS.labels(method=method).inc()

        start_time = time.perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response

        except Exception:
            logger.exception(
                "Unhandled API exception",
                extra={"http_method": method},
            )
            raise

        finally:
            duration = time.perf_counter() - start_time

            route = request.scope.get("route")
            endpoint = getattr(route, "path", None) or "unmatched"

            API_REQUEST_COUNT.labels(
                method=method,
                endpoint=endpoint,
                status_code=str(status_code),
            ).inc()

            API_REQUEST_LATENCY.labels(
                method=method,
                endpoint=endpoint,
            ).observe(duration)

            API_REQUESTS_IN_PROGRESS.labels(method=method).dec()