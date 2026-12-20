
"""Unit tests for BackgroundJobService."""

import pytest

from src.services.background_job_service import (
    BackgroundJobService,
    BackgroundJobNotFoundError,
)


class FakeRedis:
    def __init__(self):
        self.data = {}

    def hset(self, key, mapping):
        self.data[key] = dict(mapping)

    def hgetall(self, key):
        return self.data.get(key, {})

    def expire(self, key, seconds):
        return key in self.data

    def delete(self, key):
        self.data.pop(key, None)

    def ping(self):
        return True


class FakeResult:
    def __init__(
        self,
        state="PENDING",
        result=None,
        info=None,
    ):
        self.state = state
        self.result = result
        self.info = info
        self.revoked = False

    def revoke(self, terminate=False):
        self.revoked = True


class FakeCelery:
    def __init__(self):
        self.results = {}

    def AsyncResult(self, job_id):
        return self.results.get(
            job_id,
            FakeResult(),
        )


class FakeTask:
    def __init__(self):
        self.last_call = None

    def apply_async(
        self,
        *,
        kwargs,
        task_id,
        queue,
    ):
        self.last_call = {
            "kwargs": kwargs,
            "task_id": task_id,
            "queue": queue,
        }


@pytest.fixture
def dependencies():
    redis_client = FakeRedis()
    celery = FakeCelery()

    service = BackgroundJobService(
        redis_client=redis_client,
        celery_application=celery,
    )

    return service, redis_client, celery


def test_dispatch_registers_job(dependencies):
    service, redis_client, _ = dependencies
    task = FakeTask()

    response = service._dispatch(
        task_function=task,
        kwargs={"task": "Research AI"},
        tenant_id="tenant-1",
        user_id="user-1",
        job_type="agent_workflow",
        queue="agent_workflows",
    )

    assert response["status"] == "PENDING"
    assert task.last_call is not None

    key = service._job_key(response["job_id"])
    metadata = redis_client.hgetall(key)

    assert metadata["tenant_id"] == "tenant-1"
    assert metadata["user_id"] == "user-1"


def test_job_status_is_owner_scoped(dependencies):
    service, _, celery = dependencies
    task = FakeTask()

    submitted = service._dispatch(
        task_function=task,
        kwargs={"task": "Test"},
        tenant_id="tenant-1",
        user_id="user-1",
        job_type="agent_workflow",
        queue="agent_workflows",
    )

    job_id = submitted["job_id"]

    celery.results[job_id] = FakeResult(
        state="SUCCESS",
        result={"status": "completed"},
    )

    response = service.get_job(
        job_id=job_id,
        tenant_id="tenant-1",
        user_id="user-1",
    )

    assert response["status"] == "SUCCESS"
    assert response["result"]["status"] == "completed"


def test_other_tenant_cannot_read_job(dependencies):
    service, _, _ = dependencies
    task = FakeTask()

    submitted = service._dispatch(
        task_function=task,
        kwargs={},
        tenant_id="tenant-1",
        user_id="user-1",
        job_type="agent_workflow",
        queue="agent_workflows",
    )

    with pytest.raises(BackgroundJobNotFoundError):
        service.get_job(
            job_id=submitted["job_id"],
            tenant_id="tenant-2",
            user_id="user-1",
        )


def test_other_user_cannot_read_job(dependencies):
    service, _, _ = dependencies
    task = FakeTask()

    submitted = service._dispatch(
        task_function=task,
        kwargs={},
        tenant_id="tenant-1",
        user_id="user-1",
        job_type="agent_workflow",
        queue="agent_workflows",
    )

    with pytest.raises(BackgroundJobNotFoundError):
        service.get_job(
            job_id=submitted["job_id"],
            tenant_id="tenant-1",
            user_id="user-2",
        )


def test_missing_job_returns_not_found(dependencies):
    service, _, _ = dependencies

    with pytest.raises(BackgroundJobNotFoundError):
        service.get_job(
            job_id="missing-job",
            tenant_id="tenant-1",
            user_id="user-1",
        )


def test_progress_status(dependencies):
    service, _, celery = dependencies
    task = FakeTask()

    submitted = service._dispatch(
        task_function=task,
        kwargs={},
        tenant_id="tenant-1",
        user_id="user-1",
        job_type="agent_workflow",
        queue="agent_workflows",
    )

    celery.results[submitted["job_id"]] = FakeResult(
        state="PROGRESS",
        info={
            "message": "Executing workflow",
            "progress": 50,
        },
    )

    response = service.get_job(
        job_id=submitted["job_id"],
        tenant_id="tenant-1",
        user_id="user-1",
    )

    assert response["status"] == "PROGRESS"
    assert response["progress"] == 50


def test_cancel_job_requests_revocation(dependencies):
    service, _, celery = dependencies
    task = FakeTask()

    submitted = service._dispatch(
        task_function=task,
        kwargs={},
        tenant_id="tenant-1",
        user_id="user-1",
        job_type="agent_workflow",
        queue="agent_workflows",
    )

    job_id = submitted["job_id"]
    fake_result = FakeResult()
    celery.results[job_id] = fake_result

    response = service.cancel_job(
        job_id=job_id,
        tenant_id="tenant-1",
        user_id="user-1",
    )

    assert response["status"] == "REVOKE_REQUESTED"
    assert fake_result.revoked is True


def test_redis_health_check(dependencies):
    service, _, _ = dependencies

    assert service.health_check() is True
