"""Execution context shared with agents."""

from datetime import datetime, timezone
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class AgentContext(BaseModel):
    """Context passed to an individual agent."""

    execution_id: UUID = Field(default_factory=uuid4)

    tenant_id: UUID
    user_id: UUID

    conversation_id: UUID | None = None

    metadata: dict[str, str] = Field(default_factory=dict)

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
    )