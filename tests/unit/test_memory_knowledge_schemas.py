
"""Tests for memory and knowledge API schemas."""

import pytest
from pydantic import ValidationError

from src.memory.models import MemoryType
from src.schemas.memory_knowledge import (
    MemoryCreateRequest,
    MemorySearchRequestSchema,
    KnowledgeIngestRequest,
    KnowledgeSearchRequest,
)


def test_memory_create_request():
    request = MemoryCreateRequest(
        content="User completed an AI project.",
        memory_type=MemoryType.EPISODIC,
    )

    assert request.memory_type == MemoryType.EPISODIC
    assert request.importance == 0.5


def test_memory_create_rejects_empty_content():
    with pytest.raises(ValidationError):
        MemoryCreateRequest(content="")


def test_memory_search_request():
    request = MemorySearchRequestSchema(
        query="AI project",
        limit=5,
    )

    assert request.query == "AI project"
    assert request.limit == 5


def test_memory_search_rejects_invalid_limit():
    with pytest.raises(ValidationError):
        MemorySearchRequestSchema(
            query="AI project",
            limit=100,
        )


def test_knowledge_ingest_request():
    request = KnowledgeIngestRequest(
        title="AI Platform",
        content="Multi-agent platform knowledge.",
    )

    assert request.title == "AI Platform"
    assert request.source == "manual"


def test_knowledge_ingest_rejects_empty_content():
    with pytest.raises(ValidationError):
        KnowledgeIngestRequest(
            title="AI Platform",
            content="",
        )


def test_knowledge_search_request():
    request = KnowledgeSearchRequest(
        query="agent orchestration",
        limit=5,
    )

    assert request.query == "agent orchestration"
    assert request.limit == 5
