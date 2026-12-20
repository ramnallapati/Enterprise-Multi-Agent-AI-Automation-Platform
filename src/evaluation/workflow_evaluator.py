"""Evaluation of multi-step workflow execution."""

from __future__ import annotations

from typing import Any

from src.evaluation.evaluators import evaluate_required_fields
from src.evaluation.metrics import success_rate
from src.evaluation.models import (
    EvaluationCategory,
    EvaluationResult,
    EvaluationStatus,
    MetricResult,
)


class WorkflowEvaluator:
    """Evaluate workflow completion, steps and output fields."""

    def evaluate(
        self,
        workflow_name: str,
        expected_steps: list[str],
        completed_steps: list[str],
        expected_output: dict[str, Any] | None = None,
        actual_output: dict[str, Any] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> EvaluationResult:
        if not workflow_name.strip():
            raise ValueError("workflow_name cannot be empty.")

        expected = set(expected_steps)
        completed = set(completed_steps)

        step_score = (
            success_rate(len(expected & completed), len(expected))
            if expected
            else 1.0
        )

        step_metric = MetricResult(
            name="workflow_step_completion",
            score=step_score,
            threshold=1.0,
            passed=expected == completed,
            details={
                "expected_steps": sorted(expected),
                "completed_steps": sorted(completed),
                "missing_steps": sorted(expected - completed),
                "unexpected_steps": sorted(completed - expected),
            },
        )

        metrics = [step_metric]

        if expected_output is not None:
            metrics.append(
                evaluate_required_fields(
                    expected_output,
                    actual_output or {},
                )
            )

        score = sum(item.score for item in metrics) / len(metrics)
        failures = [item for item in metrics if not item.passed]

        if not failures:
            status = EvaluationStatus.PASSED
        elif score > 0:
            status = EvaluationStatus.PARTIAL
        else:
            status = EvaluationStatus.FAILED

        return EvaluationResult(
            category=EvaluationCategory.WORKFLOW,
            target=workflow_name,
            status=status,
            score=score,
            metrics=metrics,
            errors=[
                f"Metric '{item.name}' failed."
                for item in failures
            ],
            metadata=metadata or {},
        )