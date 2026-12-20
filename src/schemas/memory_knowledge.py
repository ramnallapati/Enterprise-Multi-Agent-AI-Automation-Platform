
"""API schemas for memory and knowledge management."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from src.memory.models import MemoryType


class MemoryCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=20000)
    memory_type: MemoryType = MemoryType.EPISODIC
    source: str = Field(default="agent", max_length=255)
    importance: float = Field(default=0.5, ge=0, le=1)
    metadata: dict[str, str | int | float | bool | None] = (
        Field(default_factory=dict)
    )


class MemoryResponse(BaseModel):
    memory_id: UUID
    memory_type: MemoryType
    content: str
    source: str
    importance: float
    metadata: dict
    created_at: datetime
    expires_at: datetime | None = None


class MemorySearchRequestSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=5000)
    memory_types: list[MemoryType] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=50)


class MemorySearchItem(BaseModel):
    memory: MemoryResponse
    relevance_score: float


class MemorySearchResponse(BaseModel):
    results: list[MemorySearchItem]
    total: int


class KnowledgeIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=2_000_000)
    source: str = Field(default="manual", max_length=500)
    metadata: dict[str, str | int | float | bool | None] = (
        Field(default_factory=dict)
    )


class KnowledgeIngestResponse(BaseModel):
    document_id: UUID
    title: str
    indexed_chunks: int
    status: str


class KnowledgeSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=5000)
    limit: int = Field(default=5, ge=1, le=50)


class KnowledgeSearchItem(BaseModel):
    chunk_id: str
    document_id: UUID
    title: str
    content: str
    chunk_index: int
    distance: float | None = None
    relevance_score: float
    metadata: dict = Field(default_factory=dict)


class KnowledgeSearchResponse(BaseModel):
    results: list[KnowledgeSearchItem]
    total: int


class KnowledgeDeleteResponse(BaseModel):
    document_id: UUID
    deleted_chunks: int
    status: str
