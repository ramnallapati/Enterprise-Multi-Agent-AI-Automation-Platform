
"""Tests for LangGraph orchestration service."""

from unittest.mock import MagicMock

from src.services.langgraph_orchestration_service import (
    LangGraphOrchestrationService,
)


class FakeStep:
    """Minimal test step with the interface expected by the service."""

    def model_dump(self, mode="python"):
        return {
            "step_id": "step-1",
            "task": "Research AI automation tools",
            "agent_id": "research_agent",
            "depends_on": [],
            "max_retries": 1,
            "timeout_seconds": 60,
        }


class FakeDecomposer:
    def decompose(self, task):
        return [FakeStep()]


class FailingDecomposer:
    def decompose(self, task):
        raise ValueError("Unable to decompose task")


def create_service(decomposer):
    orchestration_service = MagicMock()

    return LangGraphOrchestrationService(
        orchestration_service=orchestration_service,
        decomposer=decomposer,
    )


def test_plan_node_creates_steps():
    service = create_service(FakeDecomposer())

    result = service._plan_node(
        {
            "original_task": "Research AI automation tools",
        }
    )

    assert result["status"] == "running"
    assert result["error"] is None
    assert len(result["steps"]) == 1
    assert result["steps"][0]["step_id"] == "step-1"
    assert result["current_step_index"] == 0


def test_plan_node_handles_decomposition_failure():
    service = create_service(FailingDecomposer())

    result = service._plan_node(
        {
            "original_task": "Invalid task",
        }
    )

    assert result["status"] == "failed"
    assert result["steps"] == []
    assert "Unable to decompose task" in result["error"]


def test_finalize_node_builds_successful_output():
    service = create_service(FakeDecomposer())

    result = service._finalize_node(
        {
            "status": "completed",
            "shared_outputs": {
                "step-1": "Research completed",
                "step-2": "Report generated",
            },
        }
    )

    assert result["status"] == "completed"
    assert "Research completed" in result["final_output"]
    assert "Report generated" in result["final_output"]


def test_finalize_node_handles_failed_workflow():
    service = create_service(FakeDecomposer())

    result = service._finalize_node(
        {
            "status": "failed",
            "error": "Agent execution failed",
        }
    )

    assert result["status"] == "failed"
    assert result["final_output"] == "Agent execution failed"


def test_finalize_node_handles_completed_workflow_without_outputs():
    service = create_service(FakeDecomposer())

    result = service._finalize_node(
        {
            "status": "completed",
            "shared_outputs": {},
        }
    )

    assert result["final_output"] == (
        "Workflow completed successfully."
    )
