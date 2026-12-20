
"""Tests for background job request and response schemas."""

import pytest
from pydantic import ValidationError

from src.schemas.background_jobs import (
    WorkflowJobRequest,
    KnowledgeIngestionJobRequest,
    BackgroundJobSubmissionResponse,
    BackgroundJobStatusResponse,
)


def test_workflow_job_request():
    request = WorkflowJobRequest(
        task="Research AI automation platforms.",
        max_parallel_steps=3,
    )

    assert request.max_parallel_steps == 3


def test_workflow_job_rejects_empty_task():
    with pytest.raises(ValidationError):
        WorkflowJobRequest(task="")


def test_workflow_job_rejects_invalid_parallel_steps():
    with pytest.raises(ValidationError):
        WorkflowJobRequest(
            task="Test workflow",
            max_parallel_steps=20,
        )


def test_knowledge_ingestion_request():
    request = KnowledgeIngestionJobRequest(
        title="Platform Guide",
        content="Knowledge ingestion content.",
    )

    assert request.source == "background_upload"
    assert request.title == "Platform Guide"


def test_knowledge_ingestion_rejects_empty_content():
    with pytest.raises(ValidationError):
        KnowledgeIngestionJobRequest(
            title="Platform Guide",
            content="",
        )


def test_submission_response():
    from uuid import uuid4

    response = BackgroundJobSubmissionResponse(
        job_id=uuid4(),
        job_type="agent_workflow",
        status="PENDING",
        message="Submitted",
    )

    assert response.status == "PENDING"


def test_status_response():
    from uuid import uuid4

    response = BackgroundJobStatusResponse(
        job_id=uuid4(),
        job_type="agent_workflow",
        status="SUCCESS",
        result={"status": "completed"},
    )

    assert response.result["status"] == "completed"
