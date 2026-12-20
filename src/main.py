
"""Main entry point for the enterprise application."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.api.routes.approvals import router as approvals_router
from src.api.routes.orchestration import router as orchestration_router
from src.api.routes.agents import router as agents_router
from src.core.config import get_settings
from src.core.logging import configure_logging
from src.api.routes.auth import router as auth_router
from src.api.routes.users import router as users_router
from src.api.routes.tenants import router as tenants_router

from src.api.routes.langgraph_orchestration import (
    router as langgraph_orchestration_router,
)

from src.api.routes.memory_knowledge import (
    router as memory_knowledge_router,
)
from src.api.routes.evaluation import router as evaluation_router

from src.api.routes.background_jobs import (
    router as background_jobs_router,
)
from src.api.routes.monitoring import router as monitoring_router
from src.monitoring.middleware import RequestMonitoringMiddleware

from src.api.routes.integrations import router as integrations_router

settings = get_settings()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(application: FastAPI):
    """Manage application startup and shutdown."""

    configure_logging(settings)

    logger.info(
        "%s starting in %s mode",
        settings.app_name,
        settings.app_env,
    )

    yield

    logger.info("%s shutting down", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Enterprise Multi-Agent AI Automation Platform "
        "for intelligent business workflow automation."
    ),
    debug=settings.debug,
    lifespan=lifespan,
    docs_url=None if settings.app_env == "production" else "/docs",
    redoc_url=None if settings.app_env == "production" else "/redoc",
    openapi_url=(
        None
        if settings.app_env == "production"
        else "/openapi.json"
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", tags=["System"])
async def root() -> dict[str, str]:
    """Return application information."""

    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "status": "running",
    }


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str]:
    """Return application liveness status."""

    return {
        "status": "healthy",
        "application": settings.app_name,
    }


app.include_router(
    auth_router,
    prefix="/api/v1",
)

app.include_router(
    users_router,
    prefix="/api/v1",
)

app.include_router(
    tenants_router,
    prefix="/api/v1",
)

app.include_router(
    agents_router,
    prefix="/api/v1",
)

app.include_router(
    orchestration_router,
    prefix="/api/v1",
)

app.include_router(
    approvals_router,
    prefix="/api/v1",
)


app.include_router(
    langgraph_orchestration_router,
    prefix="/api/v1",
)



app.include_router(
    memory_knowledge_router,
    prefix="/api/v1",
)


app.include_router(
    background_jobs_router,
    prefix="/api/v1",
)

app.include_router(
    integrations_router,
    prefix="/api/v1",
)

app.include_router(evaluation_router, prefix="/api/v1")

app.add_middleware(RequestMonitoringMiddleware)

app.include_router(monitoring_router, prefix="/api/v1")