"""Standardized result returned by every agent."""

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field


class AgentExecutionStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"


class AgentResult(BaseModel):
    """Normalized output from an agent execution."""

    execution_id: UUID

    agent_id: str

    status: AgentExecutionStatus

    output: dict[str, Any] = Field(default_factory=dict)

    error: str | None = None

    execution_time_ms: float = 0.0

    started_at: datetime

    completed_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )