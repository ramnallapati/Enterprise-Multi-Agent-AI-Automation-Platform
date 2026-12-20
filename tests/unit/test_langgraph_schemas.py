
"""Tests for LangGraph workflow API schemas."""

from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.schemas.langgraph_orchestration import (
    LangGraphWorkflowRequest,
    LangGraphWorkflowResponse,
    LangGraphWorkflowStatusResponse,
    LangGraphWorkflowResumeRequest,
)


def test_valid_workflow_request():
    request = LangGraphWorkflowRequest(
        task="Research AI automation platforms",
        max_parallel_steps=3,
    )

    assert request.task == "Research AI automation platforms"
    assert request.max_parallel_steps == 3


def test_workflow_request_uses_default_parallel_limit():
    request = LangGraphWorkflowRequest(
        task="Research AI automation platforms",
    )

    assert request.max_parallel_steps == 3


@pytest.mark.parametrize(
    "max_parallel_steps",
    [0, -1, 11],
)
def test_workflow_request_rejects_invalid_parallel_limit(
    max_parallel_steps,
):
    with pytest.raises(ValidationError):
        LangGraphWorkflowRequest(
            task="Research AI automation platforms",
            max_parallel_steps=max_parallel_steps,
        )


def test_workflow_request_rejects_empty_task():
    with pytest.raises(ValidationError):
        LangGraphWorkflowRequest(task="")


def test_workflow_request_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        LangGraphWorkflowRequest(
            task="Research AI automation platforms",
            unknown_field="invalid",
        )


def test_workflow_response():
    response = LangGraphWorkflowResponse(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        user_id=uuid4(),
        task="Research AI automation platforms",
        status="completed",
        total_steps=2,
        completed_steps=2,
        current_step_index=2,
        shared_outputs={"step-1": "Research completed"},
        step_results=[],
        final_output="Completed successfully",
    )

    assert response.status == "completed"
    assert response.total_steps == 2
    assert response.completed_steps == 2


def test_workflow_status_response():
    workflow_id = uuid4()

    response = LangGraphWorkflowStatusResponse(
        workflow_id=workflow_id,
        status="running",
        current_step_index=1,
        completed_step_ids=["step-1"],
        total_steps=3,
    )

    assert response.workflow_id == workflow_id
    assert response.status == "running"
    assert response.completed_step_ids == ["step-1"]


def test_resume_request():
    workflow_id = uuid4()

    request = LangGraphWorkflowResumeRequest(
        workflow_id=workflow_id,
    )

    assert request.workflow_id == workflow_id
