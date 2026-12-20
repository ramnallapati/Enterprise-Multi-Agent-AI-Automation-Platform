
"""Domain models for knowledge documents and retrieval."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class KnowledgeDocument(BaseModel):
    """A document submitted to the knowledge base."""

    model_config = ConfigDict(extra="forbid")

    document_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    user_id: UUID

    title: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=2_000_000)

    source: str = Field(default="manual", max_length=500)

    metadata: dict[str, str | int | float | bool | None] = Field(
        default_factory=dict
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class KnowledgeChunk(BaseModel):
    """A text chunk indexed in the vector store."""

    chunk_id: str
    document_id: UUID
    tenant_id: UUID
    user_id: UUID

    title: str
    content: str

    chunk_index: int = Field(ge=0)
    metadata: dict[str, str | int | float | bool | None] = Field(
        default_factory=dict
    )


class KnowledgeSearchResult(BaseModel):
    """A retrieved knowledge chunk."""

    chunk: KnowledgeChunk
    distance: float | None = None
    relevance_score: float = Field(ge=0.0, le=1.0)
