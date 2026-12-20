"""Evaluation of individual agent outputs."""

from __future__ import annotations

from typing import Any

from src.evaluation.evaluators import (
    evaluate_answer,
    evaluate_tool_execution,
)
from src.evaluation.metrics import calculate_weighted_score
from src.evaluation.models import (
    EvaluationCategory,
    EvaluationResult,
    EvaluationStatus,
)


class AgentEvaluator:
    """Evaluate recorded agent executions without calling an LLM."""

    def evaluate(
        self,
        agent_name: str,
        expected_answer: str,
        actual_answer: str,
        expected_tools: list[str] | None = None,
        actual_tools: list[str] | None = None,
        required_keywords: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        threshold: float = 0.7,
    ) -> EvaluationResult:
        if not agent_name.strip():
            raise ValueError("agent_name cannot be empty.")

        metrics = evaluate_answer(
            expected_answer=expected_answer,
            actual_answer=actual_answer,
            required_keywords=required_keywords,
            threshold=threshold,
        )

        if expected_tools is not None:
            metrics.append(
                evaluate_tool_execution(
                    expected_tools,
                    actual_tools or [],
                )
            )

        scores = {metric.name: metric.score for metric in metrics}
        score = calculate_weighted_score(scores)

        failed_metrics = [metric for metric in metrics if not metric.passed]

        if not failed_metrics:
            status = EvaluationStatus.PASSED
        elif any(metric.score > 0 for metric in metrics):
            status = EvaluationStatus.PARTIAL
        else:
            status = EvaluationStatus.FAILED

        return EvaluationResult(
            category=EvaluationCategory.AGENT,
            target=agent_name,
            status=status,
            score=score,
            metrics=metrics,
            errors=[
                f"Metric '{metric.name}' did not meet its threshold."
                for metric in failed_metrics
            ],
            metadata=metadata or {},
        )