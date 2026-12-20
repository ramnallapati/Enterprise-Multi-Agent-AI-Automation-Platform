
"""Pydantic schemas for LangGraph workflow APIs."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LangGraphWorkflowRequest(BaseModel):
    """Request to start a LangGraph workflow."""

    model_config = ConfigDict(extra="forbid")

    task: str = Field(
        min_length=1,
        max_length=10000,
        description="Task to be executed by the multi-agent system.",
    )

    max_parallel_steps: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum number of parallel workflow steps.",
    )


class LangGraphWorkflowResponse(BaseModel):
    """Response returned after workflow execution."""

    model_config = ConfigDict(extra="forbid")

    workflow_id: UUID
    tenant_id: UUID
    user_id: UUID

    task: str

    status: str

    total_steps: int = Field(default=0, ge=0)

    completed_steps: int = Field(default=0, ge=0)

    current_step_index: int = Field(default=0, ge=0)

    shared_outputs: dict[str, str] = Field(
        default_factory=dict
    )

    step_results: list[dict[str, Any]] = Field(
        default_factory=list
    )

    final_output: str | None = None

    error: str | None = None

    created_at: datetime | None = None

    updated_at: datetime | None = None


class LangGraphWorkflowStatusResponse(BaseModel):
    """Response containing workflow execution status."""

    model_config = ConfigDict(extra="forbid")

    workflow_id: UUID

    status: str

    current_step_index: int = Field(default=0, ge=0)

    completed_step_ids: list[str] = Field(
        default_factory=list
    )

    total_steps: int = Field(default=0, ge=0)

    error: str | None = None


class LangGraphWorkflowResumeRequest(BaseModel):
    """Request to resume an interrupted workflow."""

    model_config = ConfigDict(extra="forbid")

    workflow_id: UUID
