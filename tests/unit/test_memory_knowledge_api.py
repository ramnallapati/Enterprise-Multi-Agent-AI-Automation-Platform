
"""API tests for memory and knowledge management."""

from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.dependencies.auth import get_current_user
from src.api.routes.memory_knowledge import (
    get_memory_knowledge_service,
    router,
)


@pytest.fixture
def client():
    tenant_id = uuid4()
    user_id = uuid4()

    app = FastAPI()
    app.include_router(
        router,
        prefix="/api/v1",
    )

    app.dependency_overrides[get_current_user] = lambda: (
        SimpleNamespace(
            tenant_id=tenant_id,
            id=user_id,
        )
    )

    class FakeService:
        def create_memory(self, **kwargs):
            from src.memory.models import MemoryRecord

            return MemoryRecord(
                tenant_id=kwargs["tenant_id"],
                user_id=kwargs["user_id"],
                content=kwargs["content"],
                memory_type=kwargs["memory_type"],
                source=kwargs["source"],
                importance=kwargs["importance"],
                metadata=kwargs["metadata"],
            )

        def search_memories(self, **kwargs):
            return []

        def delete_memory(self, **kwargs):
            return True

        def ingest_knowledge(self, **kwargs):
            from src.knowledge.models import KnowledgeDocument

            document = KnowledgeDocument(**kwargs)
            return document, 2

        def search_knowledge(self, **kwargs):
            return []

        def delete_knowledge(self, **kwargs):
            return 2

    fake_service = FakeService()

    app.dependency_overrides[
        get_memory_knowledge_service
    ] = lambda: fake_service

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def test_create_memory(client):
    response = client.post(
        "/api/v1/memory-knowledge/memories",
        json={
            "content": "Completed an AI project.",
            "memory_type": "episodic",
        },
    )

    assert response.status_code == 201
    assert response.json()["content"] == "Completed an AI project."


def test_search_memories(client):
    response = client.post(
        "/api/v1/memory-knowledge/memories/search",
        json={
            "query": "AI project",
            "limit": 5,
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_delete_memory(client):
    memory_id = uuid4()

    response = client.delete(
        f"/api/v1/memory-knowledge/memories/{memory_id}"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "deleted"


def test_ingest_knowledge(client):
    response = client.post(
        "/api/v1/memory-knowledge/knowledge",
        json={
            "title": "AI Platform Guide",
            "content": "Knowledge about multi-agent systems.",
        },
    )

    assert response.status_code == 201
    assert response.json()["indexed_chunks"] == 2
    assert response.json()["status"] == "indexed"


def test_search_knowledge(client):
    response = client.post(
        "/api/v1/memory-knowledge/knowledge/search",
        json={
            "query": "multi-agent systems",
            "limit": 5,
        },
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0


def test_delete_knowledge(client):
    document_id = uuid4()

    response = client.delete(
        f"/api/v1/memory-knowledge/knowledge/{document_id}"
    )

    assert response.status_code == 200
    assert response.json()["deleted_chunks"] == 2


def test_rejects_invalid_memory_type(client):
    response = client.post(
        "/api/v1/memory-knowledge/memories",
        json={
            "content": "Test memory",
            "memory_type": "invalid_type",
        },
    )

    assert response.status_code == 422
