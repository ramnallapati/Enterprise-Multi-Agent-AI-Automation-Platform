
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from src.api.dependencies.auth import get_current_user
from src.api.routes.orchestration import orchestration_service
from src.main import app
from src.orchestration.models import (
    StepExecutionRecord,
    StepStatus,
    WorkflowExecutionState,
    WorkflowStatus,
)


def make_test_user():
    return SimpleNamespace(
        id=uuid4(),
        tenant_id=uuid4(),
        email="orchestration-test@example.com",
        is_active=True,
    )


def test_execute_workflow_requires_authentication(client):
    response = client.post(
        "/api/v1/orchestration/execute",
        json={"task": "Research AI market"},
    )

    assert response.status_code in (401, 403)


def test_execute_workflow_success(client):
    test_user = make_test_user()

    app.dependency_overrides[get_current_user] = (
        lambda: test_user
    )

    fake_state = WorkflowExecutionState(
        workflow_id="workflow-test-1",
        tenant_id=str(test_user.tenant_id),
        user_id=str(test_user.id),
        original_task="Research AI market",
        status=WorkflowStatus.COMPLETED,
        records=[
            StepExecutionRecord(
                step_id="step_1",
                task="Research AI market",
                agent_id="research_agent",
                status=StepStatus.COMPLETED,
                output="Research completed",
                attempts=1,
            )
        ],
        shared_outputs={
            "step_1": "Research completed"
        },
    )

    try:
        with patch.object(
            orchestration_service,
            "execute",
            new_callable=AsyncMock,
            return_value=fake_state,
        ):
            response = client.post(
                "/api/v1/orchestration/execute",
                json={"task": "Research AI market"},
            )
    finally:
        app.dependency_overrides.pop(
            get_current_user,
            None,
        )

    assert response.status_code == 200

    body = response.json()

    assert body["workflow_id"] == "workflow-test-1"
    assert body["status"] == "completed"
    assert body["steps"][0]["status"] == "completed"


def test_execute_workflow_rejects_empty_task(client):
    test_user = make_test_user()

    app.dependency_overrides[get_current_user] = (
        lambda: test_user
    )

    try:
        response = client.post(
            "/api/v1/orchestration/execute",
            json={"task": ""},
        )
    finally:
        app.dependency_overrides.pop(
            get_current_user,
            None,
        )

    assert response.status_code == 422


def test_execute_workflow_rejects_invalid_parallel_limit(client):
    test_user = make_test_user()

    app.dependency_overrides[get_current_user] = (
        lambda: test_user
    )

    try:
        response = client.post(
            "/api/v1/orchestration/execute",
            json={
                "task": "Research AI market",
                "max_parallel_steps": 20,
            },
        )
    finally:
        app.dependency_overrides.pop(
            get_current_user,
            None,
        )

    assert response.status_code == 422
