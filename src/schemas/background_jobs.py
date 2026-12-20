
"""Pydantic schemas for background job APIs."""

from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class WorkflowJobRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: str = Field(
        min_length=1,
        max_length=10000,
    )

    max_parallel_steps: int = Field(
        default=3,
        ge=1,
        le=10,
    )


class KnowledgeIngestionJobRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(
        min_length=1,
        max_length=500,
    )

    content: str = Field(
        min_length=1,
        max_length=2_000_000,
    )

    source: str = Field(
        default="background_upload",
        max_length=500,
    )

    metadata: dict[str, str | int | float | bool | None] = (
        Field(default_factory=dict)
    )


class BackgroundJobSubmissionResponse(BaseModel):
    job_id: UUID
    job_type: str
    status: str
    message: str


class BackgroundJobStatusResponse(BaseModel):
    job_id: UUID
    job_type: str
    status: str

    progress: int | None = None
    message: str | None = None

    result: dict[str, Any] | None = None
    error: str | None = None


class BackgroundJobCancellationResponse(BaseModel):
    job_id: UUID
    status: str
    message: str
