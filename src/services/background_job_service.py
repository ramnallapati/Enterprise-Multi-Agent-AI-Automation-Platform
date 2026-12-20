
"""Application service for background job management."""

from uuid import uuid4

import redis

from celery.result import AsyncResult

from src.workers.celery_app import celery_app


class BackgroundJobNotFoundError(Exception):
    """Raised when a job does not exist or is not accessible."""


class BackgroundJobService:
    """Manage Celery jobs and tenant-scoped job ownership."""

    def __init__(
        self,
        redis_client=None,
        celery_application=None,
    ) -> None:
        self.redis_client = (
            redis_client
            if redis_client is not None
            else redis.Redis.from_url(
                celery_app.conf.broker_url,
                decode_responses=True,
            )
        )

        self.celery_application = (
            celery_application or celery_app
        )

        self.job_ttl_seconds = 86400

    @staticmethod
    def _job_key(job_id: str) -> str:
        return f"platform:background_job:{job_id}"

    def _register_job(
        self,
        *,
        job_id: str,
        tenant_id: str,
        user_id: str,
        job_type: str,
    ) -> None:
        """Register job ownership before dispatch."""

        key = self._job_key(job_id)

        self.redis_client.hset(
            key,
            mapping={
                "job_id": job_id,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "job_type": job_type,
                "status": "PENDING",
            },
        )

        self.redis_client.expire(
            key,
            self.job_ttl_seconds,
        )

    def _dispatch(
        self,
        *,
        task_function,
        kwargs: dict,
        tenant_id: str,
        user_id: str,
        job_type: str,
        queue: str,
    ) -> dict:
        """Register and dispatch a Celery task."""

        job_id = str(uuid4())

        self._register_job(
            job_id=job_id,
            tenant_id=tenant_id,
            user_id=user_id,
            job_type=job_type,
        )

        try:
            task_function.apply_async(
                kwargs=kwargs,
                task_id=job_id,
                queue=queue,
            )

        except Exception:
            self.redis_client.delete(
                self._job_key(job_id)
            )
            raise

        return {
            "job_id": job_id,
            "job_type": job_type,
            "status": "PENDING",
            "message": "Background job submitted successfully.",
        }

    def submit_workflow(
        self,
        *,
        task: str,
        tenant_id: str,
        user_id: str,
        max_parallel_steps: int = 3,
    ) -> dict:
        """Submit a multi-agent workflow to Celery."""

        from src.workers.tasks import execute_agent_workflow

        return self._dispatch(
            task_function=execute_agent_workflow,
            kwargs={
                "task": task,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "max_parallel_steps": max_parallel_steps,
            },
            tenant_id=tenant_id,
            user_id=user_id,
            job_type="agent_workflow",
            queue="agent_workflows",
        )

    def submit_knowledge_ingestion(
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
        """Submit knowledge ingestion to Celery."""

        from src.workers.tasks import ingest_knowledge

        return self._dispatch(
            task_function=ingest_knowledge,
            kwargs={
                "document_id": document_id,
                "tenant_id": tenant_id,
                "user_id": user_id,
                "title": title,
                "content": content,
                "source": source,
                "metadata": metadata or {},
            },
            tenant_id=tenant_id,
            user_id=user_id,
            job_type="knowledge_ingestion",
            queue="knowledge_ingestion",
        )

    def get_job(
        self,
        *,
        job_id: str,
        tenant_id: str,
        user_id: str,
    ) -> dict:
        """Retrieve job status after verifying ownership."""

        metadata = self.redis_client.hgetall(
            self._job_key(job_id)
        )

        if not metadata:
            raise BackgroundJobNotFoundError(
                "Background job was not found."
            )

        if (
            metadata.get("tenant_id") != tenant_id
            or metadata.get("user_id") != user_id
        ):
            raise BackgroundJobNotFoundError(
                "Background job was not found."
            )

        result = self.celery_application.AsyncResult(
            job_id
        )

        state = result.state

        response = {
            "job_id": job_id,
            "job_type": metadata.get("job_type", "unknown"),
            "status": state,
            "progress": None,
            "message": None,
            "result": None,
            "error": None,
        }

        if state == "PROGRESS" and isinstance(result.info, dict):
            response["progress"] = result.info.get("progress")
            response["message"] = result.info.get("message")

        elif state == "SUCCESS":
            response["result"] = result.result

        elif state == "FAILURE":
            response["error"] = str(result.result)

        elif state == "REVOKED":
            response["message"] = "Job was cancelled."

        return response

    def cancel_job(
        self,
        *,
        job_id: str,
        tenant_id: str,
        user_id: str,
    ) -> dict:
        """Request cancellation of an owned background job."""

        self.get_job(
            job_id=job_id,
            tenant_id=tenant_id,
            user_id=user_id,
        )

        result = self.celery_application.AsyncResult(
            job_id
        )

        result.revoke(
            terminate=False,
        )

        return {
            "job_id": job_id,
            "status": "REVOKE_REQUESTED",
            "message": "Cancellation has been requested.",
        }

    def health_check(self) -> bool:
        """Check Redis connectivity."""

        return bool(self.redis_client.ping())
