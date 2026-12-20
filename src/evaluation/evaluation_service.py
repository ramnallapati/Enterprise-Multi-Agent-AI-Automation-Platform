"""Central service for executing and tracking evaluations."""

from __future__ import annotations

from threading import RLock
from typing import Any

from src.evaluation.agent_evaluator import AgentEvaluator
from src.evaluation.models import (
    EvaluationCategory,
    EvaluationResult,
    EvaluationSummary,
)
from src.evaluation.workflow_evaluator import WorkflowEvaluator


class EvaluationService:
    """Coordinate evaluators and retain evaluation results."""

    def __init__(
        self,
        agent_evaluator: AgentEvaluator | None = None,
        workflow_evaluator: WorkflowEvaluator | None = None,
    ) -> None:
        self.agent_evaluator = agent_evaluator or AgentEvaluator()
        self.workflow_evaluator = workflow_evaluator or WorkflowEvaluator()
        self._results: dict[str, EvaluationResult] = {}
        self._lock = RLock()

    def evaluate_agent(self, **kwargs: Any) -> EvaluationResult:
        result = self.agent_evaluator.evaluate(**kwargs)
        self._save(result)
        return result

    def evaluate_workflow(self, **kwargs: Any) -> EvaluationResult:
        result = self.workflow_evaluator.evaluate(**kwargs)
        self._save(result)
        return result

    def _save(self, result: EvaluationResult) -> None:
        with self._lock:
            self._results[result.evaluation_id] = result

    def get_result(self, evaluation_id: str) -> EvaluationResult | None:
        with self._lock:
            return self._results.get(evaluation_id)

    def list_results(
        self,
        category: EvaluationCategory | None = None,
        limit: int = 100,
    ) -> list[EvaluationResult]:
        if limit < 1 or limit > 1000:
            raise ValueError("limit must be between 1 and 1000.")

        with self._lock:
            results = list(self._results.values())

        if category is not None:
            results = [
                result for result in results
                if result.category == category
                or result.category == category.value
            ]

        results.sort(
            key=lambda item: item.created_at,
            reverse=True,
        )
        return results[:limit]

    def get_summary(
        self,
        category: EvaluationCategory | None = None,
    ) -> EvaluationSummary:
        results = self.list_results(category=category, limit=1000)

        if not results:
            return EvaluationSummary()

        passed = sum(
            1 for result in results
            if result.status == "passed"
        )
        failed = sum(
            1 for result in results
            if result.status == "failed"
        )
        partial = sum(
            1 for result in results
            if result.status == "partial"
        )

        category_counts: dict[str, int] = {}
        for result in results:
            category_name = str(result.category)
            category_counts[category_name] = (
                category_counts.get(category_name, 0) + 1
            )

        return EvaluationSummary(
            total=len(results),
            passed=passed,
            failed=failed,
            partial=partial,
            average_score=sum(
                result.score for result in results
            ) / len(results),
            pass_rate=passed / len(results),
            by_category=category_counts,
        )