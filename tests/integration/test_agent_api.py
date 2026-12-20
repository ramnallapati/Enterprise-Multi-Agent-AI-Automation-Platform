"""Integration tests for the agent management API."""

import pytest

from datetime import datetime, timezone
from uuid import uuid4

from src.agents.result import AgentExecutionStatus, AgentResult

from src.core.tokens import create_access_token
from src.database.models import User

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.core.auth_config import get_auth_settings
from src.database.base import Base
from src.database.session import get_db
from src.main import app
from src.api.routes.agents import agent_service


@pytest.fixture
def client(monkeypatch):
    """Create an isolated test database and authenticated API client."""

    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "phase-five-test-secret-key-at-least-32-characters",
    )
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")

    get_auth_settings.cache_clear()

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, record):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    def override_get_db():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    # The API registry is application-scoped. Reset its built-in agents
    # to active for isolation between tests.
    for agent in agent_service.registry.list_agents():
        agent_service.activate_agent(agent.agent_id)

    with TestClient(app) as test_client:
        yield test_client

    for agent in agent_service.registry.list_agents():
        agent_service.activate_agent(agent.agent_id)

    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
    get_auth_settings.cache_clear()


def register_admin(client):
    """Register a tenant administrator and return the token."""

    response = client.post(
        "/api/v1/auth/register",
        json={
            "tenant_name": "Agent Platform Company",
            "tenant_slug": "agent-platform-company",
            "email": "admin@example.com",
            "full_name": "Platform Admin",
            "password": "StrongPassword123!",
        },
    )

    assert response.status_code == 201

    return response.json()


def headers(token):
    return {
        "Authorization": f"Bearer {token}"
    }


def test_agent_list_requires_authentication(client):
    response = client.get("/api/v1/agents")

    assert response.status_code == 401


def test_list_registered_agents(client):
    admin = register_admin(client)

    response = client.get(
        "/api/v1/agents",
        headers=headers(admin["access_token"]),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 4

    agent_ids = {
        agent["agent_id"]
        for agent in data["agents"]
    }

    assert agent_ids == {
        "research_agent",
        "planning_agent",
        "data_analysis_agent",
        "coding_agent",
    }


def test_get_research_agent(client):
    admin = register_admin(client)

    response = client.get(
        "/api/v1/agents/research_agent",
        headers=headers(admin["access_token"]),
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Research Agent"


def test_unknown_agent_returns_404(client):
    admin = register_admin(client)

    response = client.get(
        "/api/v1/agents/unknown_agent",
        headers=headers(admin["access_token"]),
    )

    assert response.status_code == 404

def test_execute_research_agent(client, monkeypatch):
    admin = register_admin(client)

    async def mock_execute_agent(**kwargs):
        """Return a deterministic result without calling the Groq API."""

        return AgentResult(
            execution_id=uuid4(),
            agent_id=kwargs["agent_id"],
            status=AgentExecutionStatus.SUCCESS,
            output={
                "execution_mode": "prepared",
                "tenant_id": str(kwargs["tenant_id"]),
            },
            error=None,
            execution_time_ms=10.0,
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc),
        )

    monkeypatch.setattr(
        agent_service,
        "execute_agent",
        mock_execute_agent,
    )

    response = client.post(
        "/api/v1/agents/research_agent/execute",
        headers=headers(admin["access_token"]),
        json={
            "task": "Research enterprise AI automation trends"
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["agent_id"] == "research_agent"
    assert data["status"] == "success"
    assert data["output"]["execution_mode"] == "prepared"
    assert data["output"]["tenant_id"] == admin["user"]["tenant_id"]


def test_execute_unknown_agent(client):
    admin = register_admin(client)

    response = client.post(
        "/api/v1/agents/unknown_agent/execute",
        headers=headers(admin["access_token"]),
        json={"task": "Test task"},
    )

    assert response.status_code == 404


def test_empty_agent_task_is_rejected(client):
    admin = register_admin(client)

    response = client.post(
        "/api/v1/agents/research_agent/execute",
        headers=headers(admin["access_token"]),
        json={"task": "   "},
    )

    assert response.status_code == 422

    
def create_employee(engine, tenant_id):
    """Create a real employee for authorization testing."""

    with Session(engine) as db:
        employee = User(
            tenant_id=UUID(tenant_id),
            email="employee@example.com",
            full_name="Test Employee",
            hashed_password="$argon2id$test-placeholder",
            role="employee",
            is_active=True,
        )

        db.add(employee)
        db.commit()
        db.refresh(employee)

        return str(employee.id)