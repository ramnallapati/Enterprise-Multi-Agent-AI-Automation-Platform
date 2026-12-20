
"""Application service for persistent LangGraph workflow execution."""

from typing import Any

from src.orchestration.checkpoint import SQLiteCheckpointManager
from src.services.langgraph_orchestration_service import (
    LangGraphOrchestrationService,
)


class LangGraphCheckpointService:
    """Execute and inspect workflows using persistent checkpoints."""

    def __init__(
        self,
        orchestration_service: LangGraphOrchestrationService | None = None,
        checkpoint_manager: SQLiteCheckpointManager | None = None,
    ) -> None:
        self.orchestration_service = (
            orchestration_service
            if orchestration_service is not None
            else LangGraphOrchestrationService()
        )

        self.checkpoint_manager = (
            checkpoint_manager
            if checkpoint_manager is not None
            else SQLiteCheckpointManager()
        )

    async def execute(
        self,
        *,
        task: str,
        tenant_id: str,
        user_id: str,
        thread_id: str,
        max_parallel_steps: int = 3,
    ) -> dict[str, Any]:
        """Execute a workflow with persistent checkpoint storage."""

        if not thread_id.strip():
            raise ValueError("thread_id cannot be empty.")

        async with self.checkpoint_manager.connection() as checkpointer:
            state = await self.orchestration_service.execute(
                task=task,
                tenant_id=tenant_id,
                user_id=user_id,
                max_parallel_steps=max_parallel_steps,
                checkpointer=checkpointer,
                thread_id=thread_id,
            )

        return dict(state)

    async def get_state(
        self,
        *,
        thread_id: str,
    ) -> dict[str, Any] | None:
        """Retrieve the latest saved state for a workflow."""

        if not thread_id.strip():
            raise ValueError("thread_id cannot be empty.")

        async with self.checkpoint_manager.connection() as checkpointer:
            snapshot = await checkpointer.aget_tuple(
                {
                    "configurable": {
                        "thread_id": thread_id,
                    }
                }
            )

        if snapshot is None:
            return None

        return {
            "thread_id": thread_id,
            "checkpoint_id": snapshot.config.get(
                "configurable", {}
            ).get("checkpoint_id"),
            "checkpoint": snapshot.checkpoint,
            "metadata": snapshot.metadata,
        }
