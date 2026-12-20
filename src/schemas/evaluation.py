"""API request and response schemas for evaluation."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from src.evaluation.models import (
    EvaluationResult,
    EvaluationSummary,
)


class AgentEvaluationRequest(BaseModel):
    agent_name: str = Field(min_length=1, max_length=150)
    expected_answer: str = Field(max_length=20000)
    actual_answer: str = Field(max_length=20000)
    expected_tools: list[str] | None = None
    actual_tools: list[str] | None = None
    required_keywords: list[str] | None = None
    threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class WorkflowEvaluationRequest(BaseModel):
    workflow_name: str = Field(min_length=1, max_length=150)
    expected_steps: list[str] = Field(default_factory=list)
    completed_steps: list[str] = Field(default_factory=list)
    expected_output: dict[str, Any] | None = None
    actual_output: dict[str, Any] | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationResponse(BaseModel):
    result: EvaluationResult


class EvaluationListResponse(BaseModel):
    results: list[EvaluationResult]
    total_returned: int


class EvaluationSummaryResponse(BaseModel):
    summary: EvaluationSummary