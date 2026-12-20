"""Monitoring and health-check API endpoints."""

from fastapi import APIRouter
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.responses import Response

from src.monitoring.service import MonitoringService

router = APIRouter(
    prefix="/monitoring",
    tags=["Monitoring"],
)


@router.get("/health/live")
async def liveness_check():
    """Check whether the API process is running."""

    return MonitoringService.get_liveness()


@router.get("/health/ready")
async def readiness_check():
    """Check whether the application can serve requests."""

    result = await MonitoringService.get_readiness()

    if result["status"] != "ready":
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=503,
            content=result,
        )

    return result


@router.get("/metrics", include_in_schema=False)
async def prometheus_metrics():
    """Expose Prometheus metrics."""

    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )