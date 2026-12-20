from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class MessageType(StrEnum):
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"
    HANDOFF = "handoff"


class CollaborationEventType(StrEnum):
    MESSAGE_SENT = "message_sent"
    MESSAGE_RECEIVED = "message_received"
    TASK_DELEGATED = "task_delegated"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    BLACKBOARD_UPDATED = "blackboard_updated"


class CollaborationMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID
    tenant_id: UUID

    sender_agent_id: str = Field(min_length=1, max_length=100)
    receiver_agent_id: str = Field(min_length=1, max_length=100)

    message_type: MessageType
    subject: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=10000)

    correlation_id: UUID | None = None
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class BlackboardEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entry_id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID
    tenant_id: UUID

    key: str = Field(min_length=1, max_length=200)
    value: dict[str, object]

    created_by: str = Field(min_length=1, max_length=100)
    updated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class DelegationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workflow_id: UUID
    tenant_id: UUID
    user_id: UUID

    source_agent_id: str = Field(min_length=1, max_length=100)
    target_agent_id: str = Field(min_length=1, max_length=100)

    task: str = Field(min_length=1, max_length=10000)
    metadata: dict[str, str] = Field(default_factory=dict)


class DelegationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    delegation_id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID

    source_agent_id: str
    target_agent_id: str

    success: bool
    output: dict[str, object] | None = None
    error: str | None = None

    execution_time_ms: float = 0.0
    completed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class CollaborationEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID
    tenant_id: UUID

    event_type: CollaborationEventType
    agent_id: str
    description: str

    metadata: dict[str, str] = Field(default_factory=dict)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )