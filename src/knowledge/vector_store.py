
"""ChromaDB vector storage for tenant-isolated knowledge."""

from pathlib import Path
from typing import Any

import chromadb

from src.knowledge.models import KnowledgeChunk


class KnowledgeVectorStore:
    """Persistent ChromaDB storage and similarity retrieval."""

    def __init__(
        self,
        persist_directory: str | Path = "data/knowledge/chroma",
        collection_name: str = "enterprise_knowledge",
    ) -> None:
        if not collection_name.strip():
            raise ValueError("Collection name cannot be empty.")

        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory)
        )

        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "Tenant-isolated knowledge"},
        )

    def upsert(self, chunks: list[KnowledgeChunk]) -> int:
        """Insert or update knowledge chunks."""

        if not chunks:
            return 0

        self.collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.content for chunk in chunks],
            metadatas=[
                {
                    "tenant_id": str(chunk.tenant_id),
                    "user_id": str(chunk.user_id),
                    "document_id": str(chunk.document_id),
                    "title": chunk.title,
                    "chunk_index": chunk.chunk_index,
                    "metadata_json": self._metadata_to_json(
                        chunk.metadata
                    ),
                }
                for chunk in chunks
            ],
        )

        return len(chunks)

    def search(
        self,
        *,
        tenant_id: str,
        query: str,
        limit: int = 5,
        user_id: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retrieve knowledge belonging to a tenant.

        If user_id is provided, retrieval is further restricted
        to that user. Omitting user_id enables tenant-wide retrieval.
        """

        query = query.strip()

        if not query:
            raise ValueError("Knowledge query cannot be empty.")

        if not 1 <= limit <= 50:
            raise ValueError("limit must be between 1 and 50.")

        where: dict[str, Any] = {
            "tenant_id": str(tenant_id)
        }

        if user_id is not None:
            where["user_id"] = str(user_id)

        results = self.collection.query(
            query_texts=[query],
            n_results=limit,
            where=where,
            include=[
                "documents",
                "metadatas",
                "distances",
            ],
        )

        documents = results.get("documents") or [[]]
        metadatas = results.get("metadatas") or [[]]
        distances = results.get("distances") or [[]]
        ids = results.get("ids") or [[]]

        output = []

        for index, content in enumerate(documents[0]):
            metadata = metadatas[0][index] or {}
            distance = distances[0][index]

            output.append(
                {
                    "chunk_id": ids[0][index],
                    "content": content,
                    "metadata": metadata,
                    "distance": distance,
                }
            )

        return output

    def delete_document(
        self,
        *,
        tenant_id: str,
        document_id: str,
    ) -> int:
        """Delete only the specified tenant's document chunks."""

        matching = self.collection.get(
            where={
                "$and": [
                    {"tenant_id": str(tenant_id)},
                    {"document_id": str(document_id)},
                ]
            },
            include=[],
        )

        ids = matching.get("ids", [])

        if ids:
            self.collection.delete(ids=ids)

        return len(ids)

    @staticmethod
    def _metadata_to_json(metadata: dict) -> str:
        import json

        return json.dumps(metadata, sort_keys=True)
