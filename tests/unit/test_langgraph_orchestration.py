
"""API tests for LangGraph workflow endpoints."""

from types import SimpleNamespace
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.dependencies.auth import get_current_user
from src.api.routes.langgraph_orchestration import (
    get_langgraph_checkpoint_service,
    router,
)


TENANT_ID = "11111111-1111-4111-8111-111111111111"
USER_ID = "22222222-2222-4222-8222-222222222222"
WORKFLOW_ID = "33333333-3333-4333-8333-333333333333"


class FakeCheckpointService:
    def __init__(self):
        self.execute_arguments = None

    async def execute(self, **kwargs):
        self.execute_arguments = kwargs

        return {
            "workflow_id": WORKFLOW_ID,
            "status": "completed",
            "steps": [
                {"step_id": "step-1"},
                {"step_id": "step-2"},
            ],
            "completed_step_ids": [
                "step-1",
                "step-2",
            ],
            "current_step_index": 2,
            "shared_outputs": {
                "step-1": "Research completed",
            },
            "step_results": [],
            "final_output": "Workflow completed",
            "error": None,
        }

    async def get_state(self, *, thread_id):
        return {
            "thread_id": thread_id,
            "checkpoint": {
                "channel_values": {
                    "tenant_id": TENANT_ID,
                    "user_id": USER_ID,
                    "status": "completed",
                    "current_step_index": 2,
                    "completed_step_ids": [
                        "step-1",
                        "step-2",
                    ],
                    "steps": [
                        {"step_id": "step-1"},
                        {"step_id": "step-2"},
                    ],
                    "error": None,
                }
            },
            "metadata": {},
        }


@pytest.fixture
def api_client():
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")

    fake_service = FakeCheckpointService()

    app.dependency_overrides[get_current_user] = lambda: (
        SimpleNamespace(
            id=USER_ID,
            tenant_id=TENANT_ID,
        )
    )

    app.dependency_overrides[
        get_langgraph_checkpoint_service
    ] = lambda: fake_service

    with TestClient(app) as client:
        yield client, fake_service

    app.dependency_overrides.clear()


def test_execute_workflow_endpoint(api_client):
    client, service = api_client

    response = client.post(
        "/api/v1/langgraph-orchestration/execute",
        json={
            "task": "Research AI automation tools",
            "max_parallel_steps": 3,
        },
    )

    assert response.status_code == 201

    body = response.json()

    assert body["workflow_id"] == WORKFLOW_ID
    assert body["tenant_id"] == TENANT_ID
    assert body["user_id"] == USER_ID
    assert body["status"] == "completed"
    assert body["total_steps"] == 2
    assert body["completed_steps"] == 2

    assert service.execute_arguments is not None
    assert service.execute_arguments["tenant_id"] == TENANT_ID
    assert service.execute_arguments["user_id"] == USER_ID
    assert service.execute_arguments["task"] == (
        "Research AI automation tools"
    )


def test_execute_workflow_rejects_empty_task(api_client):
    client, _ = api_client

    response = client.post(
        "/api/v1/langgraph-orchestration/execute",
        json={
            "task": "   ",
            "max_parallel_steps": 3,
        },
    )

    assert response.status_code == 422


def test_execute_workflow_rejects_invalid_parallel_limit(api_client):
    client, _ = api_client

    response = client.post(
        "/api/v1/langgraph-orchestration/execute",
        json={
            "task": "Research AI tools",
            "max_parallel_steps": 20,
        },
    )

    assert response.status_code == 422


def test_get_workflow_status_endpoint(api_client):
    client, _ = api_client

    response = client.get(
        f"/api/v1/langgraph-orchestration/{WORKFLOW_ID}"
    )

    assert response.status_code == 200

    body = response.json()

    assert body["workflow_id"] == WORKFLOW_ID
    assert body["status"] == "completed"
    assert body["current_step_index"] == 2
    assert body["total_steps"] == 2


def test_get_workflow_status_rejects_invalid_uuid(api_client):
    client, _ = api_client

    response = client.get(
        "/api/v1/langgraph-orchestration/not-a-valid-uuid"
    )

    assert response.status_code == 422
