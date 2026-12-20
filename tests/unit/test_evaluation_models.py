import pytest
from pydantic import ValidationError

from src.evaluation.models import (
    EvaluationCategory,
    EvaluationResult,
    EvaluationStatus,
    MetricResult,
)


def test_metric_result_creation():
    metric = MetricResult(
        name="accuracy",
        score=0.9,
        threshold=0.8,
        passed=True,
    )

    assert metric.name == "accuracy"
    assert metric.score == 0.9
    assert metric.passed is True


def test_metric_score_must_be_between_zero_and_one():
    with pytest.raises(ValidationError):
        MetricResult(
            name="accuracy",
            score=1.5,
            passed=True,
        )


def test_evaluation_result_creation():
    result = EvaluationResult(
        category=EvaluationCategory.AGENT,
        target="research_agent",
        status=EvaluationStatus.PASSED,
        score=0.95,
    )

    assert result.target == "research_agent"
    assert result.score == 0.95
    assert result.evaluation_id


def test_evaluation_result_rejects_invalid_score():
    with pytest.raises(ValidationError):
        EvaluationResult(
            category=EvaluationCategory.AGENT,
            target="research_agent",
            status=EvaluationStatus.FAILED,
            score=2.0,
        )