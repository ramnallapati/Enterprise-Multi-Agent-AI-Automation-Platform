
import pytest

from src.orchestration.decomposer import TaskDecomposer
from src.orchestration.exceptions import (
    WorkflowDependencyError,
    WorkflowValidationError,
)
from src.orchestration.models import WorkflowStepDefinition


def test_decompose_single_task():
    decomposer = TaskDecomposer()

    steps = decomposer.decompose(
        "Research the AI market"
    )

    assert len(steps) == 1
    assert steps[0].task == "Research the AI market"
    assert steps[0].depends_on == []


def test_decompose_multiple_tasks():
    decomposer = TaskDecomposer()

    steps = decomposer.decompose(
        "Research AI market; Analyze competitors; "
        "Prepare implementation plan"
    )

    assert len(steps) == 3
    assert steps[0].depends_on == []
    assert steps[1].depends_on == ["step_1"]
    assert steps[2].depends_on == ["step_2"]


def test_empty_task_raises_error():
    decomposer = TaskDecomposer()

    with pytest.raises(WorkflowValidationError):
        decomposer.decompose("   ")


def test_unknown_dependency_raises_error():
    decomposer = TaskDecomposer()

    steps = [
        WorkflowStepDefinition(
            step_id="step_1",
            task="Research AI",
            depends_on=["missing_step"],
        )
    ]

    with pytest.raises(WorkflowDependencyError):
        decomposer.validate_steps(steps)


def test_circular_dependency_raises_error():
    decomposer = TaskDecomposer()

    steps = [
        WorkflowStepDefinition(
            step_id="step_1",
            task="First task",
            depends_on=["step_2"],
        ),
        WorkflowStepDefinition(
            step_id="step_2",
            task="Second task",
            depends_on=["step_1"],
        ),
    ]

    with pytest.raises(WorkflowDependencyError):
        decomposer.validate_steps(steps)


def test_duplicate_step_ids_raise_error():
    decomposer = TaskDecomposer()

    steps = [
        WorkflowStepDefinition(
            step_id="step_1",
            task="First task",
        ),
        WorkflowStepDefinition(
            step_id="step_1",
            task="Second task",
        ),
    ]

    with pytest.raises(WorkflowValidationError):
        decomposer.validate_steps(steps)
