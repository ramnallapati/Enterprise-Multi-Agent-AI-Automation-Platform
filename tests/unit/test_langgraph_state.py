
"""Tests for LangGraph workflow state initialization."""

import pytest

from src.orchestration.langgraph_state import (
    create_initial_workflow_state,
)


def test_create_initial_workflow_state():
    state = create_initial_workflow_state(
        workflow_id="workflow-001",
        tenant_id="tenant-001",
        user_id="user-001",
        task="Research AI automation tools",
        max_parallel_steps=3,
    )

    assert state["workflow_id"] == "workflow-001"
    assert state["tenant_id"] == "tenant-001"
    assert state["user_id"] == "user-001"
    assert state["original_task"] == "Research AI automation tools"
    assert state["max_parallel_steps"] == 3
    assert state["status"] == "pending"
    assert state["steps"] == []
    assert state["completed_step_ids"] == []
    assert state["shared_outputs"] == {}
    assert state["step_results"] == []
    assert state["error"] is None


@pytest.mark.parametrize(
    "field,value",
    [
        ("workflow_id", ""),
        ("tenant_id", ""),
        ("user_id", ""),
        ("task", ""),
    ],
)
def test_rejects_empty_required_values(field, value):
    arguments = {
        "workflow_id": "workflow-001",
        "tenant_id": "tenant-001",
        "user_id": "user-001",
        "task": "Research AI automation tools",
    }

    arguments[field] = value

    with pytest.raises(ValueError):
        create_initial_workflow_state(**arguments)


@pytest.mark.parametrize("max_parallel_steps", [0, 11, -1])
def test_rejects_invalid_parallel_step_limit(max_parallel_steps):
    with pytest.raises(ValueError):
        create_initial_workflow_state(
            workflow_id="workflow-001",
            tenant_id="tenant-001",
            user_id="user-001",
            task="Research AI automation tools",
            max_parallel_steps=max_parallel_steps,
        )


@pytest.mark.parametrize("max_parallel_steps", [1, 3, 10])
def test_accepts_valid_parallel_step_limit(max_parallel_steps):
    state = create_initial_workflow_state(
        workflow_id="workflow-001",
        tenant_id="tenant-001",
        user_id="user-001",
        task="Research AI automation tools",
        max_parallel_steps=max_parallel_steps,
    )

    assert state["max_parallel_steps"] == max_parallel_steps


def test_task_is_stripped():
    state = create_initial_workflow_state(
        workflow_id="workflow-001",
        tenant_id="tenant-001",
        user_id="user-001",
        task="  Research AI tools  ",
    )

    assert state["original_task"] == "Research AI tools"
