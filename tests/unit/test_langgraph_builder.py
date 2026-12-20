
"""Tests for LangGraph workflow graph construction."""

from src.orchestration.langgraph_builder import (
    LangGraphWorkflowBuilder,
)


def test_builder_executes_plan_execute_finalize():
    execution_order = []

    def plan_node(state):
        execution_order.append("plan")

        return {
            "steps": [{"step_id": "step-1"}],
            "status": "running",
        }

    def execute_node(state):
        execution_order.append("execute")

        return {
            "status": "completed",
            "current_step_index": 1,
            "shared_outputs": {"step-1": "Completed"},
        }

    def finalize_node(state):
        execution_order.append("finalize")

        return {
            "final_output": "Workflow completed",
            "status": state["status"],
        }

    builder = LangGraphWorkflowBuilder(
        plan_node=plan_node,
        execute_node=execute_node,
        finalize_node=finalize_node,
    )

    graph = builder.build()

    result = graph.invoke(
        {
            "workflow_id": "workflow-001",
            "tenant_id": "tenant-001",
            "user_id": "user-001",
            "original_task": "Complete a task",
            "steps": [],
            "current_step_index": 0,
            "status": "pending",
        }
    )

    assert execution_order == [
        "plan",
        "execute",
        "finalize",
    ]

    assert result["status"] == "completed"
    assert result["final_output"] == "Workflow completed"


def test_builder_finalizes_when_planning_fails():
    execution_order = []

    def plan_node(state):
        execution_order.append("plan")

        return {
            "steps": [],
            "status": "failed",
            "error": "Planning failed",
        }

    def execute_node(state):
        execution_order.append("execute")
        return {}

    def finalize_node(state):
        execution_order.append("finalize")

        return {
            "final_output": state["error"],
            "status": state["status"],
        }

    builder = LangGraphWorkflowBuilder(
        plan_node=plan_node,
        execute_node=execute_node,
        finalize_node=finalize_node,
    )

    graph = builder.build()

    result = graph.invoke(
        {
            "original_task": "Invalid workflow",
            "steps": [],
            "status": "pending",
        }
    )

    assert execution_order == ["plan", "finalize"]
    assert result["status"] == "failed"
    assert result["final_output"] == "Planning failed"


def test_builder_finalizes_when_no_steps_are_created():
    execution_order = []

    def plan_node(state):
        execution_order.append("plan")

        return {
            "steps": [],
            "status": "running",
        }

    def execute_node(state):
        execution_order.append("execute")
        return {}

    def finalize_node(state):
        execution_order.append("finalize")

        return {
            "status": state["status"],
            "final_output": "No steps",
        }

    builder = LangGraphWorkflowBuilder(
        plan_node=plan_node,
        execute_node=execute_node,
        finalize_node=finalize_node,
    )

    result = builder.build().invoke(
        {
            "original_task": "Empty workflow",
            "steps": [],
            "status": "pending",
        }
    )

    assert execution_order == ["plan", "finalize"]
    assert result["final_output"] == "No steps"
