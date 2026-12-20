from src.qa.criteria import evaluate_criteria
from src.qa.models import (
    QADecision,
    QAEvaluationRequest,
    QAEvaluationResult,
    QAIssueSeverity,
)


class QAEvaluator:
    """Calculates quality scores and determines QA decisions."""

    def evaluate(
        self,
        request: QAEvaluationRequest,
    ) -> QAEvaluationResult:
        criteria_results, issues = evaluate_criteria(
            task=request.task,
            output=request.output,
        )

        total_weight = sum(
            result.weight for result in criteria_results
        )

        if total_weight <= 0:
            raise ValueError("QA criteria must have positive total weight.")

        overall_score = sum(
            result.score * result.weight
            for result in criteria_results
        ) / total_weight

        has_critical_issue = any(
            issue.severity == QAIssueSeverity.CRITICAL
            for issue in issues
        )

        has_high_issue = any(
            issue.severity == QAIssueSeverity.HIGH
            for issue in issues
        )

        if has_critical_issue:
            decision = QADecision.REJECT
        elif (
            overall_score >= request.minimum_score
            and not has_high_issue
        ):
            decision = QADecision.PASS
        else:
            decision = QADecision.REVISION_REQUIRED

        strengths = [
            result.criterion_name
            for result in criteria_results
            if result.score >= 80
        ]

        recommendations = [
            issue.recommendation for issue in issues
        ]

        if not recommendations:
            recommendations.append(
                "No immediate quality improvements identified."
            )

        if decision == QADecision.PASS:
            summary = "The agent output passed the configured QA checks."
        elif decision == QADecision.REJECT:
            summary = "The agent output contains critical quality issues."
        else:
            summary = (
                "The agent output requires revision before acceptance."
            )

        return QAEvaluationResult(
            workflow_id=request.workflow_id,
            tenant_id=request.tenant_id,
            agent_id=request.agent_id,
            decision=decision,
            overall_score=round(overall_score, 2),
            minimum_score=request.minimum_score,
            criteria_results=criteria_results,
            issues=issues,
            strengths=strengths,
            recommendations=recommendations,
            summary=summary,
            requires_human_review=(
                decision != QADecision.PASS
                or overall_score < request.minimum_score + 10
            ),
        )