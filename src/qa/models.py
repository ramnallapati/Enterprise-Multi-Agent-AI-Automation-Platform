from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field


class QADecision(StrEnum):
    PASS = "pass"
    REVISION_REQUIRED = "revision_required"
    REJECT = "reject"


class QAIssueSeverity(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class QAIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    criterion_id: str
    severity: QAIssueSeverity
    description: str
    recommendation: str


class QACriterionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    criterion_id: str
    criterion_name: str
    passed: bool
    score: float = Field(ge=0, le=100)
    weight: float = Field(gt=0, le=1)
    explanation: str


class QAEvaluationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workflow_id: UUID
    tenant_id: UUID

    agent_id: str = Field(min_length=1, max_length=100)
    task: str = Field(min_length=1, max_length=10000)
    output: str = Field(max_length=30000)

    minimum_score: float = Field(default=75.0, ge=0, le=100)
    metadata: dict[str, str] = Field(default_factory=dict)


class QAEvaluationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evaluation_id: UUID = Field(default_factory=uuid4)
    workflow_id: UUID
    tenant_id: UUID
    agent_id: str

    decision: QADecision
    overall_score: float = Field(ge=0, le=100)
    minimum_score: float = Field(ge=0, le=100)

    criteria_results: list[QACriterionResult]
    issues: list[QAIssue] = Field(default_factory=list)

    strengths: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)

    summary: str
    requires_human_review: bool = False