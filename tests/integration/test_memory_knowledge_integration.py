
"""Integration tests for persistent memory and knowledge management."""

from uuid import uuid4

from src.memory.manager import MemoryManager
from src.memory.models import MemoryType
from src.memory.repository import MemoryRepository


def test_memory_survives_repository_restart(tmp_path):
    database_path = tmp_path / "integration_memory.sqlite3"

    tenant_id = uuid4()
    user_id = uuid4()

    first_repository = MemoryRepository(database_path)
    first_manager = MemoryManager(
        repository=first_repository
    )

    saved_memory = first_manager.remember(
        tenant_id=tenant_id,
        user_id=user_id,
        content="Completed enterprise AI automation workflow.",
        memory_type=MemoryType.EPISODIC,
        importance=0.9,
    )

    # Recreate repository to simulate application restart.
    second_repository = MemoryRepository(database_path)
    second_manager = MemoryManager(
        repository=second_repository
    )

    recalled = second_manager.get(
        memory_id=saved_memory.memory_id,
        tenant_id=tenant_id,
        user_id=user_id,
    )

    assert recalled is not None
    assert recalled.content == (
        "Completed enterprise AI automation workflow."
    )


def test_tenant_cannot_retrieve_another_tenants_memory(tmp_path):
    repository = MemoryRepository(
        tmp_path / "tenant_isolation.sqlite3"
    )

    manager = MemoryManager(repository=repository)

    tenant_a = uuid4()
    tenant_b = uuid4()
    user_id = uuid4()

    memory = manager.remember(
        tenant_id=tenant_a,
        user_id=user_id,
        content="Tenant A private information.",
        memory_type=MemoryType.LONG_TERM,
    )

    result = manager.get(
        memory_id=memory.memory_id,
        tenant_id=tenant_b,
        user_id=user_id,
    )

    assert result is None


def test_memory_search_is_user_scoped(tmp_path):
    repository = MemoryRepository(
        tmp_path / "user_isolation.sqlite3"
    )

    manager = MemoryManager(repository=repository)

    tenant_id = uuid4()
    user_a = uuid4()
    user_b = uuid4()

    manager.remember(
        tenant_id=tenant_id,
        user_id=user_a,
        content="Private project information.",
    )

    manager.remember(
        tenant_id=tenant_id,
        user_id=user_b,
        content="Different private project information.",
    )

    results = manager.recall(
        tenant_id=tenant_id,
        user_id=user_a,
        query="private project information",
    )

    assert len(results) == 1
    assert results[0].memory.user_id == user_a
