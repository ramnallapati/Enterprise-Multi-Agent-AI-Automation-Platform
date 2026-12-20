
"""Knowledge ingestion and retrieval service."""

from uuid import UUID, uuid5, NAMESPACE_URL

from src.knowledge.models import (
    KnowledgeDocument,
    KnowledgeChunk,
    KnowledgeSearchResult,
)
from src.knowledge.vector_store import KnowledgeVectorStore


class KnowledgeService:
    """Manage knowledge documents and their vector representations."""

    def __init__(
        self,
        vector_store: KnowledgeVectorStore | None = None,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> None:
        if chunk_size < 100:
            raise ValueError("chunk_size must be at least 100.")

        if chunk_overlap < 0 or chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be non-negative and smaller "
                "than chunk_size."
            )

        self.vector_store = vector_store or KnowledgeVectorStore()
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def ingest(
        self,
        document: KnowledgeDocument,
    ) -> int:
        """Split and index a knowledge document."""

        chunks = self._split_document(document)

        return self.vector_store.upsert(chunks)

    def _split_document(
        self,
        document: KnowledgeDocument,
    ) -> list[KnowledgeChunk]:
        """Split text into overlapping character-based chunks."""

        content = document.content.strip()

        if not content:
            raise ValueError("Document content cannot be empty.")

        chunks = []
        start = 0
        index = 0

        while start < len(content):
            end = min(
                start + self.chunk_size,
                len(content),
            )

            if end < len(content):
                boundary = content.rfind(
                    " ",
                    start,
                    end,
                )

                if boundary > start + self.chunk_size // 2:
                    end = boundary

            chunk_content = content[start:end].strip()

            if chunk_content:
                chunk_id = str(
                    uuid5(
                        NAMESPACE_URL,
                        (
                            f"{document.document_id}:"
                            f"{index}"
                        ),
                    )
                )

                chunks.append(
                    KnowledgeChunk(
                        chunk_id=chunk_id,
                        document_id=document.document_id,
                        tenant_id=document.tenant_id,
                        user_id=document.user_id,
                        title=document.title,
                        content=chunk_content,
                        chunk_index=index,
                        metadata=document.metadata,
                    )
                )

            if end >= len(content):
                break

            next_start = max(
                start + 1,
                end - self.chunk_overlap,
            )

            start = next_start
            index += 1

        return chunks

    def search(
        self,
        *,
        tenant_id: UUID,
        query: str,
        limit: int = 5,
        user_id: UUID | None = None,
    ) -> list[KnowledgeSearchResult]:
        """Retrieve relevant chunks from the tenant knowledge base."""

        raw_results = self.vector_store.search(
            tenant_id=str(tenant_id),
            user_id=(
                str(user_id)
                if user_id is not None
                else None
            ),
            query=query,
            limit=limit,
        )

        results = []

        for item in raw_results:
            metadata = item["metadata"]
            distance = item["distance"]

            # Chroma's distance is not a calibrated probability.
            # This is a display-oriented score, not a confidence.
            relevance_score = (
                1.0 / (1.0 + max(0.0, float(distance)))
                if distance is not None
                else 0.0
            )

            chunk = KnowledgeChunk(
                chunk_id=item["chunk_id"],
                document_id=metadata["document_id"],
                tenant_id=metadata["tenant_id"],
                user_id=metadata["user_id"],
                title=metadata["title"],
                content=item["content"],
                chunk_index=metadata["chunk_index"],
                metadata=self._decode_metadata(metadata),
            )

            results.append(
                KnowledgeSearchResult(
                    chunk=chunk,
                    distance=distance,
                    relevance_score=min(
                        1.0,
                        max(0.0, relevance_score),
                    ),
                )
            )

        return results

    def delete_document(
        self,
        *,
        tenant_id: UUID,
        document_id: UUID,
    ) -> int:
        """Remove a document from one tenant's knowledge base."""

        return self.vector_store.delete_document(
            tenant_id=str(tenant_id),
            document_id=str(document_id),
        )

    @staticmethod
    def _decode_metadata(metadata: dict) -> dict:
        import json

        raw = metadata.get("metadata_json", "{}")

        try:
            value = json.loads(raw)
        except (TypeError, ValueError):
            value = {}

        return value if isinstance(value, dict) else {}
