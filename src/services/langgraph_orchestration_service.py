
"""Application service integrating LangGraph with the existing
multi-agent orchestration engine.

LangGraph manages the workflow lifecycle:
    PLAN -> EXECUTE -> FINALIZE

The existing Phase 12 OrchestrationService remains responsible for
agent selection, dependency-aware execution, retries, and step records.
"""

from typing import Any

from src.orchestration.decomposer import TaskDecomposer
from src.orchestration.models import WorkflowStepDefinition
from src.orchestration.langgraph_builder import (
    LangGraphWorkflowBuilder,
)
from src.orchestration.langgraph_state import (
    LangGraphWorkflowState,
    create_initial_workflow_state,
)
from src.services.orchestration_service import OrchestrationService


class LangGraphOrchestrationService:
    """Coordinates LangGraph workflow execution."""

    def __init__(
        self,
        orchestration_service: OrchestrationService | None = None,
        decomposer: TaskDecomposer | None = None,
    ) -> None:
        self.orchestration_service = (
            orchestration_service
            if orchestration_service is not None
            else OrchestrationService()
        )

        self.decomposer = (
            decomposer
            if decomposer is not None
            else TaskDecomposer()
        )

        self.builder = LangGraphWorkflowBuilder(
            plan_node=self._plan_node,
            execute_node=self._execute_node,
            finalize_node=self._finalize_node,
        )

    def _plan_node(
        self,
        state: LangGraphWorkflowState,
    ) -> dict[str, Any]:
        """Create and validate the workflow plan."""

        try:
            steps = self.decomposer.decompose(
                state["original_task"]
            )

            return {
                "steps": [
                    step.model_dump(mode="json")
                    for step in steps
                ],
                "status": "running",
                "error": None,
                "current_step_index": 0,
                "completed_step_ids": [],
                "step_results": [],
                "shared_outputs": {},
            }

        except Exception as exc:
            return {
                "steps": [],
                "status": "failed",
                "error": str(exc),
            }

    async def _execute_node(
        self,
        state: LangGraphWorkflowState,
    ) -> dict[str, Any]:
        """Execute the planned workflow using Phase 12."""

        try:
            serialized_steps = state.get("steps", [])

            steps = [
                WorkflowStepDefinition.model_validate(step)
                for step in serialized_steps
            ]

            if not steps:
                return {
                    "status": "failed",
                    "error": "Workflow contains no executable steps.",
                }

            execution_state = (
                await self.orchestration_service.execute(
                    task=state["original_task"],
                    tenant_id=state["tenant_id"],
                    user_id=state["user_id"],
                    steps=steps,
                    max_parallel_steps=state.get(
                        "max_parallel_steps",
                        3,
                    ),
                )
            )

            records = execution_state.records

            completed_step_ids = [
                record.step_id
                for record in records
                if record.status.value == "completed"
            ]

            step_results = [
                record.model_dump(mode="json")
                for record in records
            ]

            return {
                "steps": [
                    step.model_dump(mode="json")
                    for step in execution_state.steps
                ],
                "workflow_id": execution_state.workflow_id,
                "status": execution_state.status.value,
                "current_step_index": len(records),
                "completed_step_ids": completed_step_ids,
                "shared_outputs": execution_state.shared_outputs,
                "step_results": step_results,
                "error": execution_state.error,
            }

        except Exception as exc:
            return {
                "status": "failed",
                "error": str(exc),
            }

    def _finalize_node(
        self,
        state: LangGraphWorkflowState,
    ) -> dict[str, Any]:
        """Build the final workflow response."""

        status = state.get("status", "failed")

        if status == "completed":
            outputs = state.get("shared_outputs", {})

            if outputs:
                final_output = "\n\n".join(
                    f"{step_id}:\n{output}"
                    for step_id, output in outputs.items()
                )
            else:
                final_output = "Workflow completed successfully."
        else:
            final_output = (
                state.get("error")
                or "Workflow did not complete successfully."
            )

        return {
            "final_output": final_output,
            "status": status,
        }

    async def execute(
        self,
        *,
        task: str,
        tenant_id: str,
        user_id: str,
        max_parallel_steps: int = 3,
        checkpointer: Any | None = None,
        thread_id: str | None = None,
    ) -> LangGraphWorkflowState:
        """Execute a workflow through the compiled LangGraph graph.

        Args:
            task: User's original workflow request.
            tenant_id: Tenant identifier.
            user_id: User identifier.
            max_parallel_steps: Maximum parallel steps supported
                by the existing Phase 12 orchestration engine.
            checkpointer: Optional LangGraph checkpointer.
            thread_id: Optional LangGraph checkpoint thread ID.

        Returns:
            Final LangGraph workflow state.
        """

        initial_state = create_initial_workflow_state(
            workflow_id=thread_id or self._new_workflow_id(),
            tenant_id=tenant_id,
            user_id=user_id,
            task=task,
            max_parallel_steps=max_parallel_steps,
        )

        graph = self.builder.build(
            checkpointer=checkpointer,
        )

        config = {
            "configurable": {
                "thread_id": (
                    thread_id or initial_state["workflow_id"]
                )
            }
        }

        result = await graph.ainvoke(
            initial_state,
            config=config,
        )

        return LangGraphWorkflowState(**result)

    @staticmethod
    def _new_workflow_id() -> str:
        """Generate a unique workflow identifier."""

        from uuid import uuid4

        return str(uuid4())
