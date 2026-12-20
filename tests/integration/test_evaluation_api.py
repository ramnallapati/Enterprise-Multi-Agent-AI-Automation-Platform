import pytest
from fastapi.testclient import TestClient

from src.api.dependencies.auth import get_current_user
from src.main import app


@pytest.fixture
def client():
    app.dependency_overrides[get_current_user] = lambda: {
        "user_id": "evaluation_test_user",
        "tenant_id": "test_tenant",
        "roles": ["admin"],
    }

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.pop(get_current_user, None)


def test_evaluate_agent_endpoint(client):
    response = client.post(
        "/api/v1/evaluation/agents",
        json={
            "agent_name": "research_agent",
            "expected_answer": "Python is a programming language",
            "actual_answer": "Python is a programming language",
            "expected_tools": ["web_search"],
            "actual_tools": ["web_search"],
            "required_keywords": ["Python"],
        },
    )

    assert response.status_code == 201

    payload = response.json()
    assert payload["result"]["target"] == "research_agent"
    assert payload["result"]["status"] == "passed"


def test_evaluate_workflow_endpoint(client):
    response = client.post(
        "/api/v1/evaluation/workflows",
        json={
            "workflow_name": "research_workflow",
            "expected_steps": ["research", "summarize"],
            "completed_steps": ["research", "summarize"],
            "expected_output": {"status": "complete"},
            "actual_output": {"status": "complete"},
        },
    )

    assert response.status_code == 201
    assert response.json()["result"]["status"] == "passed"


def test_evaluation_summary_endpoint(client):
    response = client.get("/api/v1/evaluation/summary")

    assert response.status_code == 200
    assert "summary" in response.json()


def test_evaluation_list_endpoint(client):
    response = client.get("/api/v1/evaluation/results?limit=10")

    assert response.status_code == 200
    assert "results" in response.json()


def test_evaluation_endpoint_requires_authentication():
    app.dependency_overrides.pop(get_current_user, None)

    with TestClient(app) as unauthenticated_client:
        response = unauthenticated_client.get(
            "/api/v1/evaluation/summary"
        )

    assert response.status_code in (401, 403)