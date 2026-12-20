
import asyncio

from src.orchestration.decomposer import TaskDecomposer
from src.orchestration.exceptions import WorkflowValidationError
from src.orchestration.executor import StepExecutor
from src.orchestration.models import (
    StepExecutionRecord,
    StepStatus,
    WorkflowExecutionState,
    WorkflowStatus,
)
from src.orchestration.selector import AgentSelector
from src.orchestration.state import WorkflowStateManager


class MultiAgentOrchestrator:
    """Coordinates sequential and parallel agent execution."""

    def __init__(self, agent_service):
        self.agent_service = agent_service
        self.registry = agent_service.registry

        self.decomposer = TaskDecomposer()
        self.selector = AgentSelector()
        self.state_manager = WorkflowStateManager()
        self.step_executor = StepExecutor(self.selector)

    async def execute_workflow(
        self,
        task: str,
        tenant_id: str,
        user_id: str,
        steps=None,
        max_parallel_steps: int = 3,
    ) -> WorkflowExecutionState:
        if not task.strip():
            raise WorkflowValidationError(
                "Workflow task cannot be empty."
            )

        if not 1 <= max_parallel_steps <= 10:
            raise WorkflowValidationError(
                "max_parallel_steps must be between 1 and 10."
            )

        workflow_steps = (
            steps if steps is not None
            else self.decomposer.decompose(task)
        )

        self.decomposer.validate_steps(workflow_steps)

        state = self.state_manager.create(
            tenant_id=tenant_id,
            user_id=user_id,
            task=task,
            steps=workflow_steps,
        )

        self.state_manager.set_running(state)

        pending = {
            step.step_id: step
            for step in workflow_steps
        }

        completed = set()
        failed = set()
        skipped = set()

        while pending:
            # Skip steps whose dependencies failed or were skipped.
            blocked = [
                step_id
                for step_id, step in pending.items()
                if set(step.depends_on) & (failed | skipped)
            ]

            for step_id in blocked:
                step = pending.pop(step_id)
                skipped.add(step_id)

                self.state_manager.update_step(
                    state,
                    StepExecutionRecord(
                        step_id=step_id,
                        task=step.task,
                        status=StepStatus.SKIPPED,
                        error="A workflow dependency did not complete.",
                    ),
                )

            ready = [
                step
                for step in pending.values()
                if set(step.depends_on).issubset(completed)
            ]

            if not ready:
                if pending:
                    self.state_manager.set_failed(
                        state,
                        "Workflow could not make further progress.",
                    )
                    return state
                break

            batch = ready[:max_parallel_steps]

            async def run_step(step):
                dependency_outputs = {
                    dependency: state.shared_outputs.get(
                        dependency, ""
                    )
                    for dependency in step.depends_on
                }

                return await self.step_executor.execute(
                    step=step,
                    registry=self.registry,
                    tenant_id=tenant_id,
                    user_id=user_id,
                    dependency_outputs=dependency_outputs,
                    workflow_id=state.workflow_id,
                )

            results = await asyncio.gather(
                *(run_step(step) for step in batch)
            )

            for step, record in zip(batch, results):
                pending.pop(step.step_id)
                self.state_manager.update_step(state, record)

                if record.status == StepStatus.COMPLETED:
                    completed.add(step.step_id)
                else:
                    failed.add(step.step_id)

        if failed or skipped:
            self.state_manager.set_failed(
                state,
                "One or more workflow steps did not complete.",
            )
        else:
            self.state_manager.set_completed(state)

        return state
