
from src.orchestration.models import (
    StepExecutionRecord,
    StepStatus,
    WorkflowStatus,
)
from src.orchestration.state import WorkflowStateManager
from src.orchestration.models import WorkflowStepDefinition


def test_create_workflow_state():
    manager = WorkflowStateManager()

    steps = [
        WorkflowStepDefinition(
            step_id="step_1",
            task="Research AI",
        )
    ]

    state = manager.create(
        tenant_id="tenant-1",
        user_id="user-1",
        task="Research AI",
        steps=steps,
    )

    assert state.status == WorkflowStatus.PENDING
    assert state.tenant_id == "tenant-1"
    assert len(state.records) == 1


def test_update_step_and_shared_output():
    manager = WorkflowStateManager()

    steps = [
        WorkflowStepDefinition(
            step_id="step_1",
            task="Research AI",
        )
    ]

    state = manager.create(
        tenant_id="tenant-1",
        user_id="user-1",
        task="Research AI",
        steps=steps,
    )

    record = StepExecutionRecord(
        step_id="step_1",
        task="Research AI",
        status=StepStatus.COMPLETED,
        output="Research completed",
    )

    manager.update_step(state, record)

    assert state.shared_outputs["step_1"] == "Research completed"
    assert manager.get_record(state, "step_1").status == (
        StepStatus.COMPLETED
    )


def test_set_workflow_completed():
    manager = WorkflowStateManager()

    state = manager.create(
        tenant_id="tenant-1",
        user_id="user-1",
        task="Research AI",
        steps=[
            WorkflowStepDefinition(
                step_id="step_1",
                task="Research AI",
            )
        ],
    )

    manager.set_completed(state)

    assert state.status == WorkflowStatus.COMPLETED


def test_set_workflow_failed():
    manager = WorkflowStateManager()

    state = manager.create(
        tenant_id="tenant-1",
        user_id="user-1",
        task="Research AI",
        steps=[
            WorkflowStepDefinition(
                step_id="step_1",
                task="Research AI",
            )
        ],
    )

    manager.set_failed(state, "Execution failed")

    assert state.status == WorkflowStatus.FAILED
    assert state.error == "Execution failed"
