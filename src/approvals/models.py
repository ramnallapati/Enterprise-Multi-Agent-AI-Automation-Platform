from datetime import datetime, timedelta, timezone
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    EXECUTING = "executing"
    EXECUTED = "executed"
    EXECUTION_FAILED = "execution_failed"


class ApprovalDecision(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"


class ApprovalPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID
    tenant_id: UUID

    requested_by: UUID
    agent_id: str = Field(min_length=1, max_length=100)

    action_type: str = Field(min_length=1, max_length=100)
    action_description: str = Field(min_length=1, max_length=2000)
    action_payload: dict[str, object] = Field(default_factory=dict)

    priority: ApprovalPriority = ApprovalPriority.MEDIUM

    authorized_approver_ids: list[UUID] = Field(min_length=1)

    status: ApprovalStatus = ApprovalStatus.PENDING

    rejection_reason: str | None = Field(
        default=None,
        max_length=2000,
    )

    requested_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    expires_at: datetime = Field(
        default_factory=lambda: (
            datetime.now(timezone.utc) + timedelta(hours=24)
        )
    )

    decided_at: datetime | None = None
    decided_by: UUID | None = None

    execution_started_at: datetime | None = None
    executed_at: datetime | None = None
    execution_error: str | None = Field(
        default=None,
        max_length=2000,
    )

    @model_validator(mode="after")
    def validate_approval_request(self):
        if self.expires_at <= self.requested_at:
            raise ValueError(
                "expires_at must be later than requested_at."
            )

        if len(set(self.authorized_approver_ids)) != len(
            self.authorized_approver_ids
        ):
            raise ValueError(
                "Approver IDs must not contain duplicates."
            )

        return self


class ApprovalDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: ApprovalDecision
    comment: str | None = Field(
        default=None,
        max_length=2000,
    )


class ApprovalHistoryEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    history_id: UUID = Field(default_factory=uuid4)
    approval_id: UUID
    tenant_id: UUID

    actor_id: UUID | None = None
    action: str = Field(min_length=1, max_length=100)
    previous_status: ApprovalStatus | None = None
    new_status: ApprovalStatus

    comment: str | None = Field(
        default=None,
        max_length=2000,
    )

    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ApprovalExecutionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approval_id: UUID
    success: bool
    status: ApprovalStatus

    output: dict[str, object] | None = None
    error: str | None = None

    execution_time_ms: float = 0.0