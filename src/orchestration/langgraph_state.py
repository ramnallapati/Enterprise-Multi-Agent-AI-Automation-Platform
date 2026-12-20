
"""Shared state definitions for LangGraph workflow execution."""

from typing import Any, TypedDict


class LangGraphWorkflowState(TypedDict, total=False):
    """
    State shared by all nodes in a LangGraph workflow.

    Values are kept serializable wherever possible to support
    checkpoint persistence and workflow recovery.
    """

    # Workflow identity and ownership
    workflow_id: str
    tenant_id: str
    user_id: str

    # Original user request
    original_task: str

    # Workflow execution configuration
    max_parallel_steps: int

    # Serialized workflow plan
    steps: list[dict[str, Any]]

    # Current workflow progress
    current_step_index: int
    completed_step_ids: list[str]
    failed_step_id: str | None

    # Execution outputs
    shared_outputs: dict[str, str]
    step_results: list[dict[str, Any]]

    # Workflow status
    status: str
    error: str | None

    # Final workflow response
    final_output: str | None

    # Execution metadata
    execution_attempt: int
    created_at: str | None
    updated_at: str | None


def create_initial_workflow_state(
    *,
    workflow_id: str,
    tenant_id: str,
    user_id: str,
    task: str,
    max_parallel_steps: int = 3,
) -> LangGraphWorkflowState:
    """
    Create the initial state for a new LangGraph workflow.

    Args:
        workflow_id: Unique workflow identifier.
        tenant_id: Tenant that owns the workflow.
        user_id: User who initiated the workflow.
        task: Original task submitted by the user.
        max_parallel_steps: Maximum permitted parallel steps.

    Returns:
        Initialized LangGraph workflow state.

    Raises:
        ValueError: If required values are invalid.
    """

    if not workflow_id.strip():
        raise ValueError("workflow_id cannot be empty.")

    if not tenant_id.strip():
        raise ValueError("tenant_id cannot be empty.")

    if not user_id.strip():
        raise ValueError("user_id cannot be empty.")

    if not task.strip():
        raise ValueError("task cannot be empty.")

    if not 1 <= max_parallel_steps <= 10:
        raise ValueError(
            "max_parallel_steps must be between 1 and 10."
        )

    return LangGraphWorkflowState(
        workflow_id=workflow_id,
        tenant_id=tenant_id,
        user_id=user_id,
        original_task=task.strip(),
        max_parallel_steps=max_parallel_steps,
        steps=[],
        current_step_index=0,
        completed_step_ids=[],
        failed_step_id=None,
        shared_outputs={},
        step_results=[],
        status="pending",
        error=None,
        final_output=None,
        execution_attempt=0,
        created_at=None,
        updated_at=None,
    )
