
"""Memory lifecycle and retrieval management."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

from src.memory.models import (
    MemoryRecord,
    MemoryType,
    MemorySearchRequest,
    MemorySearchResult,
)
from src.memory.repository import MemoryRepository


class MemoryManager:
    """Manage short-term, long-term, episodic and semantic memory."""

    def __init__(
        self,
        repository: MemoryRepository | None = None,
        short_term_ttl_hours: int = 24,
    ) -> None:
        if short_term_ttl_hours < 1:
            raise ValueError(
                "short_term_ttl_hours must be at least 1."
            )

        self.repository = repository or MemoryRepository()
        self.short_term_ttl_hours = short_term_ttl_hours

    def remember(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        content: str,
        memory_type: MemoryType = MemoryType.EPISODIC,
        source: str = "agent",
        importance: float = 0.5,
        metadata: dict | None = None,
    ) -> MemoryRecord:
        """Create and persist a memory."""

        content = content.strip()

        if not content:
            raise ValueError("Memory content cannot be empty.")

        if not 0.0 <= importance <= 1.0:
            raise ValueError("Importance must be between 0 and 1.")

        expires_at = None

        if memory_type == MemoryType.SHORT_TERM:
            expires_at = datetime.now(
                timezone.utc
            ) + timedelta(
                hours=self.short_term_ttl_hours
            )

        memory = MemoryRecord(
            tenant_id=tenant_id,
            user_id=user_id,
            memory_type=memory_type,
            content=content,
            source=source,
            importance=importance,
            metadata=metadata or {},
            expires_at=expires_at,
        )

        return self.repository.save(memory)

    def recall(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        query: str,
        memory_types: list[MemoryType] | None = None,
        limit: int = 10,
    ) -> list[MemorySearchResult]:
        """Recall relevant memories for a user."""

        request = MemorySearchRequest(
            tenant_id=tenant_id,
            user_id=user_id,
            query=query,
            memory_types=memory_types or [],
            limit=limit,
        )

        return self.repository.search(request)

    def get(
        self,
        *,
        memory_id: UUID,
        tenant_id: UUID,
        user_id: UUID,
    ) -> MemoryRecord | None:
        return self.repository.get(
            memory_id,
            tenant_id,
            user_id,
        )

    def forget(
        self,
        *,
        memory_id: UUID,
        tenant_id: UUID,
        user_id: UUID,
    ) -> bool:
        return self.repository.delete(
            memory_id,
            tenant_id,
            user_id,
        )

    def list_memories(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        limit: int = 100,
    ) -> list[MemoryRecord]:
        if not 1 <= limit <= 500:
            raise ValueError("limit must be between 1 and 500.")

        return self.repository.list_user_memories(
            tenant_id,
            user_id,
            limit,
        )
