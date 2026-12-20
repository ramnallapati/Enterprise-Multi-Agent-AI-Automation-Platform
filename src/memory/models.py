
"""Domain models for multi-agent memory management."""

from datetime import datetime, timezone
from enum import Enum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class MemoryType(str, Enum):
    SHORT_TERM = "short_term"
    LONG_TERM = "long_term"
    EPISODIC = "episodic"
    SEMANTIC = "semantic"


class MemoryRecord(BaseModel):
    """A persistent memory item belonging to a user and tenant."""

    model_config = ConfigDict(extra="forbid")

    memory_id: UUID = Field(default_factory=uuid4)
    tenant_id: UUID
    user_id: UUID
    memory_type: MemoryType

    content: str = Field(min_length=1, max_length=20000)

    source: str = Field(default="agent", max_length=255)

    metadata: dict[str, str | int | float | bool | None] = Field(
        default_factory=dict
    )

    importance: float = Field(default=0.5, ge=0.0, le=1.0)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    expires_at: datetime | None = None


class MemorySearchResult(BaseModel):
    """A memory returned from a retrieval operation."""

    memory: MemoryRecord
    relevance_score: float = Field(ge=0.0, le=1.0)


class MemorySearchRequest(BaseModel):
    """Internal memory retrieval parameters."""

    tenant_id: UUID
    user_id: UUID
    query: str = Field(min_length=1, max_length=5000)
    memory_types: list[MemoryType] = Field(default_factory=list)
    limit: int = Field(default=10, ge=1, le=50)
