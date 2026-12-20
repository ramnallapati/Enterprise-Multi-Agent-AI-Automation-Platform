
"""Integration tests for persistent LangGraph checkpoints."""

import pytest

from langgraph.graph import END, START, StateGraph

from src.orchestration.checkpoint import (
    SQLiteCheckpointManager,
)
from src.orchestration.langgraph_state import (
    LangGraphWorkflowState,
)


@pytest.mark.asyncio
async def test_langgraph_checkpoint_is_persisted(tmp_path):
    database_path = tmp_path / "checkpoints" / "test.sqlite"

    manager = SQLiteCheckpointManager(
        database_path=database_path,
    )

    def complete_workflow(state):
        return {
            "status": "completed",
            "final_output": "Checkpoint integration successful",
        }

    graph_builder = StateGraph(LangGraphWorkflowState)

    graph_builder.add_node(
        "complete",
        complete_workflow,
    )

    graph_builder.add_edge(START, "complete")
    graph_builder.add_edge("complete", END)

    async with manager.connection() as checkpointer:
        graph = graph_builder.compile(
            checkpointer=checkpointer,
        )

        result = await graph.ainvoke(
            {
                "workflow_id": "workflow-integration-001",
                "tenant_id": "tenant-001",
                "user_id": "user-001",
                "original_task": "Test checkpoint persistence",
                "status": "running",
                "steps": [],
                "current_step_index": 0,
                "completed_step_ids": [],
                "shared_outputs": {},
                "step_results": [],
            },
            config={
                "configurable": {
                    "thread_id": "integration-thread-001",
                }
            },
        )

        assert result["status"] == "completed"

        snapshot = await checkpointer.aget_tuple(
            {
                "configurable": {
                    "thread_id": "integration-thread-001",
                }
            }
        )

        assert snapshot is not None

        saved_values = snapshot.checkpoint["channel_values"]

        assert saved_values["status"] == "completed"
        assert (
            saved_values["final_output"]
            == "Checkpoint integration successful"
        )

    assert database_path.exists()
