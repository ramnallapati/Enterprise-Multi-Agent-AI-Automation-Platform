
from pydantic import BaseModel, ConfigDict, Field

from src.orchestration.models import (
    StepExecutionRecord,
    WorkflowStepDefinition,
    WorkflowStatus,
)


class WorkflowExecutionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: str = Field(min_length=1, max_length=10000)
    steps: list[WorkflowStepDefinition] | None = None
    max_parallel_steps: int = Field(default=3, ge=1, le=10)


class WorkflowExecutionResponse(BaseModel):
    workflow_id: str
    task: str
    status: WorkflowStatus
    steps: list[StepExecutionRecord]
    shared_outputs: dict[str, str]
    error: str | None = None
