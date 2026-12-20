
"""Unit tests for knowledge ingestion and retrieval."""

from uuid import uuid4

from src.knowledge.models import (
    KnowledgeDocument,
    KnowledgeChunk,
)
from src.knowledge.service import KnowledgeService


class FakeVectorStore:
    def __init__(self):
        self.saved_chunks = []
        self.deleted_documents = []

    def upsert(self, chunks):
        self.saved_chunks.extend(chunks)
        return len(chunks)

    def search(self, **kwargs):
        if not self.saved_chunks:
            return []

        chunk = self.saved_chunks[0]

        return [
            {
                "chunk_id": chunk.chunk_id,
                "content": chunk.content,
                "metadata": {
                    "tenant_id": str(chunk.tenant_id),
                    "user_id": str(chunk.user_id),
                    "document_id": str(chunk.document_id),
                    "title": chunk.title,
                    "chunk_index": chunk.chunk_index,
                    "metadata_json": "{}",
                },
                "distance": 0.25,
            }
        ]

    def delete_document(self, **kwargs):
        self.deleted_documents.append(kwargs)
        return 1


def create_document(content):
    return KnowledgeDocument(
        tenant_id=uuid4(),
        user_id=uuid4(),
        title="AI Platform Guide",
        content=content,
    )


def test_ingest_document():
    store = FakeVectorStore()
    service = KnowledgeService(
        vector_store=store,
        chunk_size=200,
        chunk_overlap=30,
    )

    document = create_document(
        "AI automation and multi-agent systems. " * 30
    )

    count = service.ingest(document)

    assert count > 1
    assert len(store.saved_chunks) == count


def test_chunk_metadata_is_preserved():
    store = FakeVectorStore()
    service = KnowledgeService(
        vector_store=store,
        chunk_size=200,
        chunk_overlap=20,
    )

    document = create_document(
        "Enterprise knowledge retrieval content."
    )

    service.ingest(document)

    chunk = store.saved_chunks[0]

    assert chunk.tenant_id == document.tenant_id
    assert chunk.user_id == document.user_id
    assert chunk.document_id == document.document_id


def test_chunk_ids_are_deterministic():
    store = FakeVectorStore()
    service = KnowledgeService(
        vector_store=store,
        chunk_size=200,
        chunk_overlap=20,
    )

    document = create_document(
        "Deterministic document chunk identifiers."
    )

    first = service._split_document(document)
    second = service._split_document(document)

    assert first[0].chunk_id == second[0].chunk_id


def test_empty_document_is_rejected():
    store = FakeVectorStore()
    service = KnowledgeService(vector_store=store)

    document = create_document(" ")

    try:
        service.ingest(document)
        assert False, "Expected ValueError"
    except ValueError:
        pass


def test_search_knowledge():
    store = FakeVectorStore()
    service = KnowledgeService(
        vector_store=store,
        chunk_size=200,
        chunk_overlap=20,
    )

    document = create_document(
        "Knowledge retrieval for multi-agent AI systems."
    )

    service.ingest(document)

    results = service.search(
        tenant_id=document.tenant_id,
        user_id=document.user_id,
        query="multi-agent AI",
    )

    assert len(results) == 1
    assert results[0].chunk.document_id == document.document_id
    assert results[0].relevance_score > 0


def test_delete_knowledge():
    store = FakeVectorStore()
    service = KnowledgeService(vector_store=store)

    tenant_id = uuid4()
    document_id = uuid4()

    deleted = service.delete_document(
        tenant_id=tenant_id,
        document_id=document_id,
    )

    assert deleted == 1
    assert store.deleted_documents[0]["tenant_id"] == str(tenant_id)


def test_invalid_chunk_configuration():
    try:
        KnowledgeService(
            vector_store=FakeVectorStore(),
            chunk_size=100,
            chunk_overlap=100,
        )
        assert False, "Expected ValueError"
    except ValueError:
        pass
