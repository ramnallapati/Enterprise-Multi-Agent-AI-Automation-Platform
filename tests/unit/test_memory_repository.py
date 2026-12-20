
"""Unit tests for the persistent memory repository."""

from uuid import uuid4

from src.memory.models import (
    MemoryRecord,
    MemoryType,
    MemorySearchRequest,
)
from src.memory.repository import MemoryRepository


def test_save_and_get_memory(tmp_path):
    repository = MemoryRepository(
        tmp_path / "memories.sqlite3"
    )

    tenant_id = uuid4()
    user_id = uuid4()

    memory = MemoryRecord(
        tenant_id=tenant_id,
        user_id=user_id,
        memory_type=MemoryType.EPISODIC,
        content="User completed an AI research workflow.",
    )

    repository.save(memory)

    result = repository.get(
        memory.memory_id,
        tenant_id,
        user_id,
    )

    assert result is not None
    assert result.memory_id == memory.memory_id
    assert result.content == memory.content


def test_memory_tenant_isolation(tmp_path):
    repository = MemoryRepository(
        tmp_path / "memories.sqlite3"
    )

    tenant_id = uuid4()
    user_id = uuid4()

    memory = MemoryRecord(
        tenant_id=tenant_id,
        user_id=user_id,
        memory_type=MemoryType.LONG_TERM,
        content="Confidential tenant information.",
    )

    repository.save(memory)

    result = repository.get(
        memory.memory_id,
        uuid4(),
        user_id,
    )

    assert result is None


def test_memory_user_isolation(tmp_path):
    repository = MemoryRepository(
        tmp_path / "memories.sqlite3"
    )

    tenant_id = uuid4()
    user_id = uuid4()

    memory = MemoryRecord(
        tenant_id=tenant_id,
        user_id=user_id,
        memory_type=MemoryType.EPISODIC,
        content="Private user information.",
    )

    repository.save(memory)

    result = repository.get(
        memory.memory_id,
        tenant_id,
        uuid4(),
    )

    assert result is None


def test_search_memory(tmp_path):
    repository = MemoryRepository(
        tmp_path / "memories.sqlite3"
    )

    tenant_id = uuid4()
    user_id = uuid4()

    repository.save(
        MemoryRecord(
            tenant_id=tenant_id,
            user_id=user_id,
            memory_type=MemoryType.EPISODIC,
            content="The user completed an AI research project.",
        )
    )

    results = repository.search(
        MemorySearchRequest(
            tenant_id=tenant_id,
            user_id=user_id,
            query="AI research",
        )
    )

    assert len(results) == 1
    assert results[0].relevance_score > 0


def test_delete_memory(tmp_path):
    repository = MemoryRepository(
        tmp_path / "memories.sqlite3"
    )

    tenant_id = uuid4()
    user_id = uuid4()

    memory = MemoryRecord(
        tenant_id=tenant_id,
        user_id=user_id,
        memory_type=MemoryType.EPISODIC,
        content="Delete this memory.",
    )

    repository.save(memory)

    deleted = repository.delete(
        memory.memory_id,
        tenant_id,
        user_id,
    )

    assert deleted is True

    assert repository.get(
        memory.memory_id,
        tenant_id,
        user_id,
    ) is None


def test_list_user_memories(tmp_path):
    repository = MemoryRepository(
        tmp_path / "memories.sqlite3"
    )

    tenant_id = uuid4()
    user_id = uuid4()

    for index in range(3):
        repository.save(
            MemoryRecord(
                tenant_id=tenant_id,
                user_id=user_id,
                memory_type=MemoryType.EPISODIC,
                content=f"Completed project {index}.",
            )
        )

    results = repository.list_user_memories(
        tenant_id,
        user_id,
    )

    assert len(results) == 3
