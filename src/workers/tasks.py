
"""Background tasks for multi-agent workflows and knowledge ingestion."""

import asyncio
import logging
from uuid import UUID

from src.workers.celery_app import celery_app


logger = logging.getLogger(__name__)


@celery_app.task(
    bind=True,
    name="platform.execute_agent_workflow",
    max_retries=3,
    default_retry_delay=10,
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    retry_backoff_max=120,
    retry_jitter=True,
)
def execute_agent_workflow(
    self,
    *,
    task: str,
    tenant_id: str,
    user_id: str,
    max_parallel_steps: int = 3,
) -> dict:
    """Execute a LangGraph workflow in a Celery worker."""

    logger.info(
        "Starting background workflow job %s",
        self.request.id,
    )

    self.update_state(
        state="PROGRESS",
        meta={
            "message": "Initializing AI workflow.",
            "progress": 5,
        },
    )

    try:
        from src.services.langgraph_checkpoint_service import (
            LangGraphCheckpointService,
        )

        service = LangGraphCheckpointService()

        async def run_workflow():
            return await service.execute(
                task=task,
                tenant_id=tenant_id,
                user_id=user_id,
                thread_id=self.request.id,
                max_parallel_steps=max_parallel_steps,
            )

        self.update_state(
            state="PROGRESS",
            meta={
                "message": "Executing multi-agent workflow.",
                "progress": 25,
            },
        )

        result = asyncio.run(run_workflow())

        output = {
            "workflow_id": str(result.get("workflow_id", "")),
            "status": result.get("status", "unknown"),
            "final_output": result.get("final_output"),
            "error": result.get("error"),
        }

        if output["status"] == "failed":
            raise RuntimeError(
                output["error"] or "Workflow execution failed."
            )

        logger.info(
            "Background workflow job %s completed",
            self.request.id,
        )

        return output

    except (ConnectionError, TimeoutError):
        logger.exception(
            "Transient error in workflow job %s",
            self.request.id,
        )
        raise

    except Exception:
        logger.exception(
            "Workflow job %s failed",
            self.request.id,
        )
        raise


@celery_app.task(
    bind=True,
    name="platform.ingest_knowledge",
    max_retries=3,
    default_retry_delay=10,
    autoretry_for=(ConnectionError, TimeoutError),
    retry_backoff=True,
    retry_backoff_max=120,
    retry_jitter=True,
)
def ingest_knowledge(
    self,
    *,
    document_id: str,
    tenant_id: str,
    user_id: str,
    title: str,
    content: str,
    source: str = "background_upload",
    metadata: dict | None = None,
) -> dict:
    """Ingest a knowledge document in a background worker."""

    logger.info(
        "Starting knowledge ingestion job %s",
        self.request.id,
    )

    self.update_state(
        state="PROGRESS",
        meta={
            "message": "Preparing knowledge document.",
            "progress": 10,
        },
    )

    try:
        from src.knowledge.models import KnowledgeDocument
        from src.knowledge.service import KnowledgeService

        document = KnowledgeDocument(
            document_id=UUID(document_id),
            tenant_id=UUID(tenant_id),
            user_id=UUID(user_id),
            title=title,
            content=content,
            source=source,
            metadata=metadata or {},
        )

        service = KnowledgeService()

        self.update_state(
            state="PROGRESS",
            meta={
                "message": "Splitting and indexing document.",
                "progress": 50,
            },
        )

        indexed_chunks = service.ingest(document)

        logger.info(
            "Knowledge ingestion job %s completed",
            self.request.id,
        )

        return {
            "document_id": str(document.document_id),
            "title": document.title,
            "indexed_chunks": indexed_chunks,
            "status": "indexed",
        }

    except (ConnectionError, TimeoutError):
        logger.exception(
            "Transient knowledge ingestion error in job %s",
            self.request.id,
        )
        raise

    except Exception:
        logger.exception(
            "Knowledge ingestion job %s failed",
            self.request.id,
        )
        raise
