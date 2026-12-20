
"""Integration tests for the background job lifecycle."""

from src.services.background_job_service import (
    BackgroundJobService,
)


class InMemoryRedis:
    def __init__(self):
        self.records = {}

    def hset(self, key, mapping):
        self.records[key] = dict(mapping)

    def hgetall(self, key):
        return self.records.get(key, {})

    def expire(self, key, seconds):
        return True

    def delete(self, key):
        self.records.pop(key, None)

    def ping(self):
        return True


class InMemoryResult:
    def __init__(self):
        self.state = "PENDING"
        self.result = None
        self.info = None
        self.revoked = False

    def revoke(self, terminate=False):
        self.revoked = True
        self.state = "REVOKED"


class InMemoryCelery:
    def __init__(self):
        self.results = {}

    def AsyncResult(self, job_id):
        if job_id not in self.results:
            self.results[job_id] = InMemoryResult()

        return self.results[job_id]


class InMemoryTask:
    def __init__(self, celery):
        self.celery = celery
        self.calls = []

    def apply_async(self, *, kwargs, task_id, queue):
        self.calls.append(
            {
                "kwargs": kwargs,
                "task_id": task_id,
                "queue": queue,
            }
        )

        self.celery.results[task_id] = InMemoryResult()


def test_complete_background_job_lifecycle():
    redis_client = InMemoryRedis()
    celery = InMemoryCelery()

    service = BackgroundJobService(
        redis_client=redis_client,
        celery_application=celery,
    )

    task = InMemoryTask(celery)

    # 1. Submit job.
    submitted = service._dispatch(
        task_function=task,
        kwargs={"task": "Research AI platforms"},
        tenant_id="tenant-100",
        user_id="user-100",
        job_type="agent_workflow",
        queue="agent_workflows",
    )

    job_id = submitted["job_id"]

    assert submitted["status"] == "PENDING"
    assert len(task.calls) == 1

    # 2. Check pending status.
    pending = service.get_job(
        job_id=job_id,
        tenant_id="tenant-100",
        user_id="user-100",
    )

    assert pending["status"] == "PENDING"

    # 3. Simulate worker progress.
    celery.results[job_id].state = "PROGRESS"
    celery.results[job_id].info = {
        "progress": 50,
        "message": "Workflow running",
    }

    progress = service.get_job(
        job_id=job_id,
        tenant_id="tenant-100",
        user_id="user-100",
    )

    assert progress["status"] == "PROGRESS"
    assert progress["progress"] == 50

    # 4. Simulate successful completion.
    celery.results[job_id].state = "SUCCESS"
    celery.results[job_id].result = {
        "status": "completed",
        "final_output": "Research completed.",
    }

    completed = service.get_job(
        job_id=job_id,
        tenant_id="tenant-100",
        user_id="user-100",
    )

    assert completed["status"] == "SUCCESS"
    assert completed["result"]["status"] == "completed"


def test_background_job_cancellation():
    redis_client = InMemoryRedis()
    celery = InMemoryCelery()

    service = BackgroundJobService(
        redis_client=redis_client,
        celery_application=celery,
    )

    task = InMemoryTask(celery)

    submitted = service._dispatch(
        task_function=task,
        kwargs={},
        tenant_id="tenant-200",
        user_id="user-200",
        job_type="agent_workflow",
        queue="agent_workflows",
    )

    response = service.cancel_job(
        job_id=submitted["job_id"],
        tenant_id="tenant-200",
        user_id="user-200",
    )

    assert response["status"] == "REVOKE_REQUESTED"

    assert (
        celery.results[submitted["job_id"]].revoked
        is True
    )
