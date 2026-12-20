
"""Application service for memory and knowledge management."""

from uuid import UUID

from src.knowledge.models import KnowledgeDocument
from src.knowledge.service import KnowledgeService
from src.memory.manager import MemoryManager
from src.memory.models import MemoryType


class MemoryKnowledgeService:
    """Unified application service for agent memory and knowledge."""

    def __init__(
        self,
        memory_manager: MemoryManager | None = None,
        knowledge_service: KnowledgeService | None = None,
    ) -> None:
        self.memory_manager = (
            memory_manager or MemoryManager()
        )

        self.knowledge_service = (
            knowledge_service or KnowledgeService()
        )

    def create_memory(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        content: str,
        memory_type: MemoryType,
        source: str,
        importance: float,
        metadata: dict | None = None,
    ):
        return self.memory_manager.remember(
            tenant_id=tenant_id,
            user_id=user_id,
            content=content,
            memory_type=memory_type,
            source=source,
            importance=importance,
            metadata=metadata,
        )

    def search_memories(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        query: str,
        memory_types: list[MemoryType] | None = None,
        limit: int = 10,
    ):
        return self.memory_manager.recall(
            tenant_id=tenant_id,
            user_id=user_id,
            query=query,
            memory_types=memory_types,
            limit=limit,
        )

    def delete_memory(
        self,
        *,
        memory_id: UUID,
        tenant_id: UUID,
        user_id: UUID,
    ) -> bool:
        return self.memory_manager.forget(
            memory_id=memory_id,
            tenant_id=tenant_id,
            user_id=user_id,
        )

    def ingest_knowledge(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        title: str,
        content: str,
        source: str,
        metadata: dict | None = None,
    ):
        document = KnowledgeDocument(
            tenant_id=tenant_id,
            user_id=user_id,
            title=title,
            content=content,
            source=source,
            metadata=metadata or {},
        )

        indexed_chunks = self.knowledge_service.ingest(
            document
        )

        return document, indexed_chunks

    def search_knowledge(
        self,
        *,
        tenant_id: UUID,
        user_id: UUID,
        query: str,
        limit: int = 5,
    ):
        return self.knowledge_service.search(
            tenant_id=tenant_id,
            user_id=user_id,
            query=query,
            limit=limit,
        )

    def delete_knowledge(
        self,
        *,
        tenant_id: UUID,
        document_id: UUID,
    ) -> int:
        return self.knowledge_service.delete_document(
            tenant_id=tenant_id,
            document_id=document_id,
        )
