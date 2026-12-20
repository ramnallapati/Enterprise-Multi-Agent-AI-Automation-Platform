
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class WorkflowStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class WorkflowStepDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step_id: str = Field(
        default_factory=lambda: str(uuid4())
    )
    task: str = Field(min_length=1, max_length=10000)
    agent_id: str | None = None
    depends_on: list[str] = Field(default_factory=list)
    max_retries: int = Field(default=1, ge=0, le=3)
    timeout_seconds: float = Field(default=60, gt=0, le=300)

    @model_validator(mode="after")
    def validate_dependencies(self):
        if self.step_id in self.depends_on:
            raise ValueError("A step cannot depend on itself.")

        if len(self.depends_on) != len(set(self.depends_on)):
            raise ValueError("Duplicate dependencies are not allowed.")

        return self


class StepExecutionRecord(BaseModel):
    step_id: str
    task: str
    agent_id: str | None = None
    status: StepStatus = StepStatus.PENDING
    output: str | None = None
    error: str | None = None
    attempts: int = 0
    execution_time_ms: float = 0


class WorkflowExecutionState(BaseModel):
    workflow_id: str = Field(
        default_factory=lambda: str(uuid4())
    )
    tenant_id: str
    user_id: str
    original_task: str
    status: WorkflowStatus = WorkflowStatus.PENDING
    steps: list[WorkflowStepDefinition] = Field(default_factory=list)
    records: list[StepExecutionRecord] = Field(default_factory=list)
    shared_outputs: dict[str, str] = Field(default_factory=dict)
    error: str | None = None
