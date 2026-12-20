
"""Celery application configuration."""

import os

from celery import Celery
from kombu import Queue


REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6379",
)

CELERY_BROKER_URL = os.getenv(
    "CELERY_BROKER_URL",
    f"{REDIS_URL}/0",
)

CELERY_RESULT_BACKEND = os.getenv(
    "CELERY_RESULT_BACKEND",
    f"{REDIS_URL}/1",
)

celery_app = Celery(
    "enterprise_multi_agent_platform",
    broker=CELERY_BROKER_URL,
    backend=CELERY_RESULT_BACKEND,
    include=["src.workers.tasks"],
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],

    # Time configuration
    timezone="UTC",
    enable_utc=True,

    # Worker reliability
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,

    # Task execution
    task_track_started=True,
    task_time_limit=1800,
    task_soft_time_limit=1500,

    # Result retention
    result_expires=86400,

    # Broker connection
    broker_connection_retry_on_startup=True,

    # Queues
    task_default_queue="default",
    task_queues=(
        Queue("default"),
        Queue("agent_workflows"),
        Queue("knowledge_ingestion"),
    ),

    # Task routing
    task_routes={
        "platform.execute_agent_workflow": {
            "queue": "agent_workflows",
        },
        "platform.ingest_knowledge": {
            "queue": "knowledge_ingestion",
        },
    },
)

celery_app.autodiscover_tasks(
    ["src.workers"],
)
