
from src.orchestration.models import (
    StepExecutionRecord,
    StepStatus,
    WorkflowExecutionState,
    WorkflowStatus,
)


class WorkflowStateManager:
    """Maintains workflow and step execution state."""

    def create(
        self,
        tenant_id: str,
        user_id: str,
        task: str,
        steps,
    ) -> WorkflowExecutionState:
        records = [
            StepExecutionRecord(
                step_id=step.step_id,
                task=step.task,
            )
            for step in steps
        ]

        return WorkflowExecutionState(
            tenant_id=tenant_id,
            user_id=user_id,
            original_task=task,
            steps=steps,
            records=records,
        )

    def update_step(
        self,
        state: WorkflowExecutionState,
        record: StepExecutionRecord,
    ) -> None:
        for index, existing in enumerate(state.records):
            if existing.step_id == record.step_id:
                state.records[index] = record
                break

        if record.status == StepStatus.COMPLETED:
            state.shared_outputs[record.step_id] = (
                record.output or ""
            )

    def get_record(
        self,
        state: WorkflowExecutionState,
        step_id: str,
    ) -> StepExecutionRecord:
        for record in state.records:
            if record.step_id == step_id:
                return record

        raise KeyError(f"Step '{step_id}' was not found.")

    def set_running(
        self,
        state: WorkflowExecutionState,
    ) -> None:
        state.status = WorkflowStatus.RUNNING

    def set_completed(
        self,
        state: WorkflowExecutionState,
    ) -> None:
        state.status = WorkflowStatus.COMPLETED

    def set_failed(
        self,
        state: WorkflowExecutionState,
        error: str | None = None,
    ) -> None:
        state.status = WorkflowStatus.FAILED
        state.error = error
