
import re

from src.orchestration.exceptions import (
    WorkflowDependencyError,
    WorkflowValidationError,
)
from src.orchestration.models import WorkflowStepDefinition


class TaskDecomposer:
    """Creates a basic sequential plan from a user task."""

    def decompose(self, task: str) -> list[WorkflowStepDefinition]:
        cleaned_task = task.strip()

        if not cleaned_task:
            raise WorkflowValidationError(
                "Task cannot be empty."
            )

        # Split on new lines or semicolons.
        parts = [
            part.strip(" \t\r\n-")
            for part in re.split(r"[\n;]+", cleaned_task)
            if part.strip(" \t\r\n-")
        ]

        if not parts:
            raise WorkflowValidationError(
                "Unable to create workflow steps."
            )

        steps = []
        previous_step_id = None

        for index, part in enumerate(parts, start=1):
            step_id = f"step_{index}"

            dependencies = (
                [previous_step_id]
                if previous_step_id is not None
                else []
            )

            steps.append(
                WorkflowStepDefinition(
                    step_id=step_id,
                    task=part,
                    depends_on=dependencies,
                )
            )

            previous_step_id = step_id

        self.validate_steps(steps)
        return steps

    def validate_steps(
        self,
        steps: list[WorkflowStepDefinition],
    ) -> None:
        if not steps:
            raise WorkflowValidationError(
                "A workflow must contain at least one step."
            )

        step_ids = {step.step_id for step in steps}

        if len(step_ids) != len(steps):
            raise WorkflowValidationError(
                "Workflow step IDs must be unique."
            )

        for step in steps:
            for dependency in step.depends_on:
                if dependency not in step_ids:
                    raise WorkflowDependencyError(
                        f"Unknown dependency: {dependency}"
                    )

        # Detect circular dependencies.
        dependencies = {
            step.step_id: set(step.depends_on)
            for step in steps
        }

        completed = set()

        while dependencies:
            ready = {
                step_id
                for step_id, required in dependencies.items()
                if required.issubset(completed)
            }

            if not ready:
                raise WorkflowDependencyError(
                    "Circular workflow dependencies detected."
                )

            completed.update(ready)

            for step_id in ready:
                dependencies.pop(step_id)

