"""Core data models for platform evaluation."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field, ConfigDict


class EvaluationStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    PARTIAL = "partial"


class EvaluationCategory(str, Enum):
    AGENT = "agent"
    WORKFLOW = "workflow"
    TOOL = "tool"
    API = "api"
    SECURITY = "security"
    PERFORMANCE = "performance"


class MetricResult(BaseModel):
    """A single measurable evaluation result."""

    name: str
    score: float = Field(ge=0.0, le=1.0)
    threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    passed: bool
    details: dict[str, Any] = Field(default_factory=dict)


class EvaluationResult(BaseModel):
    """Complete result for one evaluation run."""

    model_config = ConfigDict(use_enum_values=True)

    evaluation_id: str = Field(default_factory=lambda: str(uuid4()))
    category: EvaluationCategory
    target: str
    status: EvaluationStatus
    score: float = Field(ge=0.0, le=1.0)
    metrics: list[MetricResult] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class EvaluationSummary(BaseModel):
    """Aggregated statistics for a collection of evaluations."""

    total: int = 0
    passed: int = 0
    failed: int = 0
    partial: int = 0
    average_score: float = 0.0
    pass_rate: float = 0.0
    by_category: dict[str, int] = Field(default_factory=dict)