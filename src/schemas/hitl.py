
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class QAReviewSubmission(BaseModel):
    workflow_id: UUID
    agent_id: str = Field(min_length=1, max_length=100)
    task: str = Field(min_length=1, max_length=10_000)
    output: str = Field(max_length=30_000)

    action_type: str = Field(
        default="qa_reviewed_work",
        min_length=1,
        max_length=100,
    )
    action_description: str = Field(
        min_length=1,
        max_length=2_000,
    )
    action_payload: dict[str, Any] = Field(default_factory=dict)

    authorized_approver_ids: list[UUID] = Field(min_length=1)
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    expires_in_hours: int = Field(default=24, ge=1, le=168)


class ApprovalDecisionInput(BaseModel):
    decision: Literal["approve", "reject"]
    rejection_reason: str | None = Field(
        default=None,
        max_length=2_000,
    )

    model_config = ConfigDict(extra="forbid")


class ApprovalModificationInput(BaseModel):
    action_description: str = Field(
        min_length=1,
        max_length=2_000,
    )
    action_payload: dict[str, Any]
    reason: str = Field(min_length=1, max_length=2_000)


class ApprovalListQuery(BaseModel):
    workflow_id: UUID | None = None
    status: str | None = None
    limit: int = Field(default=100, ge=1, le=500)


class QAReviewResponse(BaseModel):
    qa_evaluation: dict[str, Any]
    approval_request: dict[str, Any] | None


class ApprovalActionResponse(BaseModel):
    approval: dict[str, Any]


class ApprovalHistoryResponse(BaseModel):
    approval_id: UUID
    history: list[dict[str, Any]]


class WorkflowResumeResponse(BaseModel):
    approval_id: UUID
    execution_result: Any
