
from datetime import datetime, timezone
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ToolCategory(StrEnum):
    COMPUTATION = "computation"
    INFORMATION = "information"
    TEXT_PROCESSING = "text_processing"


class ToolStatus(StrEnum):
    SUCCESS = "success"
    FAILED = "failed"
    DENIED = "denied"


class ToolInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CalculatorInput(ToolInput):
    expression: str = Field(min_length=1, max_length=500)


class DateTimeInput(ToolInput):
    timezone_name: str = Field(
        default="UTC",
        min_length=1,
        max_length=100,
    )


class TextAnalysisInput(ToolInput):
    text: str = Field(min_length=1, max_length=20000)


class ToolExecutionResult(BaseModel):
    tool_id: str
    status: ToolStatus
    result: dict | None = None
    error: str | None = None
    execution_time_ms: float = 0


class ToolAuditRecord(BaseModel):
    tool_id: str
    agent_id: str
    tenant_id: str
    user_id: str
    status: ToolStatus
    execution_time_ms: float
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
