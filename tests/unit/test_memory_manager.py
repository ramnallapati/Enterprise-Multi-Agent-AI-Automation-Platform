
"""Unit tests for the memory manager."""

from uuid import uuid4

import pytest

from src.memory.manager import MemoryManager
from src.memory.models import MemoryType
from src.memory.repository import MemoryRepository


@pytest.fixture
def manager(tmp_path):
    repository = MemoryRepository(
        tmp_path / "memories.sqlite3"
    )
    return MemoryManager(repository=repository)


def test_remember_memory(manager):
    memory = manager.remember(
        tenant_id=uuid4(),
        user_id=uuid4(),
        content="Completed a research task.",
        memory_type=MemoryType.EPISODIC,
        importance=0.8,
    )

    assert memory.content == "Completed a research task."
    assert memory.importance == 0.8


def test_short_term_memory_has_expiration(manager):
    memory = manager.remember(
        tenant_id=uuid4(),
        user_id=uuid4(),
        content="Temporary conversation context.",
        memory_type=MemoryType.SHORT_TERM,
    )

    assert memory.expires_at is not None


def test_long_term_memory_has_no_default_expiration(manager):
    memory = manager.remember(
        tenant_id=uuid4(),
        user_id=uuid4(),
        content="Long-term user preference.",
        memory_type=MemoryType.LONG_TERM,
    )

    assert memory.expires_at is None


def test_rejects_empty_memory(manager):
    with pytest.raises(ValueError):
        manager.remember(
            tenant_id=uuid4(),
            user_id=uuid4(),
            content="   ",
        )


def test_rejects_invalid_importance(manager):
    with pytest.raises(ValueError):
        manager.remember(
            tenant_id=uuid4(),
            user_id=uuid4(),
            content="Test memory",
            importance=1.5,
        )


def test_recall_memory(manager):
    tenant_id = uuid4()
    user_id = uuid4()

    manager.remember(
        tenant_id=tenant_id,
        user_id=user_id,
        content="Completed an AI automation project.",
        memory_type=MemoryType.EPISODIC,
    )

    results = manager.recall(
        tenant_id=tenant_id,
        user_id=user_id,
        query="AI automation",
    )

    assert len(results) == 1


def test_forget_memory(manager):
    tenant_id = uuid4()
    user_id = uuid4()

    memory = manager.remember(
        tenant_id=tenant_id,
        user_id=user_id,
        content="Temporary memory.",
    )

    assert manager.forget(
        memory_id=memory.memory_id,
        tenant_id=tenant_id,
        user_id=user_id,
    )

    assert manager.get(
        memory_id=memory.memory_id,
        tenant_id=tenant_id,
        user_id=user_id,
    ) is None


def test_list_memories_rejects_invalid_limit(manager):
    with pytest.raises(ValueError):
        manager.list_memories(
            tenant_id=uuid4(),
            user_id=uuid4(),
            limit=0,
        )
