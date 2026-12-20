"""Evaluation helpers for common AI quality checks."""

from __future__ import annotations

from typing import Any

from src.evaluation.metrics import (
    exact_match_score,
    keyword_coverage,
    token_precision_recall_f1,
)
from src.evaluation.models import MetricResult


def evaluate_answer(
    expected_answer: str,
    actual_answer: str,
    required_keywords: list[str] | None = None,
    threshold: float = 0.7,
) -> list[MetricResult]:
    """Evaluate answer similarity and required keyword coverage."""
    _, _, f1 = token_precision_recall_f1(
        expected_answer,
        actual_answer,
    )

    metrics = [
        MetricResult(
            name="token_f1",
            score=f1,
            threshold=threshold,
            passed=f1 >= threshold,
            details={"comparison": "token overlap"},
        ),
        MetricResult(
            name="exact_match",
            score=exact_match_score(expected_answer, actual_answer),
            threshold=1.0,
            passed=exact_match_score(
                expected_answer,
                actual_answer,
            ) == 1.0,
        ),
    ]

    if required_keywords is not None:
        coverage = keyword_coverage(
            actual_answer,
            required_keywords,
        )
        metrics.append(
            MetricResult(
                name="keyword_coverage",
                score=coverage,
                threshold=threshold,
                passed=coverage >= threshold,
                details={"required_keywords": required_keywords},
            )
        )

    return metrics


def evaluate_tool_execution(
    expected_tools: list[str],
    actual_tools: list[str],
) -> MetricResult:
    """Compare expected and actual tool names."""
    expected = set(expected_tools)
    actual = set(actual_tools)

    if not expected and not actual:
        score = 1.0
    elif not expected:
        score = 0.0
    else:
        score = len(expected & actual) / len(expected)

    return MetricResult(
        name="tool_selection_accuracy",
        score=score,
        threshold=1.0,
        passed=expected == actual,
        details={
            "expected_tools": sorted(expected),
            "actual_tools": sorted(actual),
            "missing_tools": sorted(expected - actual),
            "unexpected_tools": sorted(actual - expected),
        },
    )


def evaluate_required_fields(
    expected: dict[str, Any],
    actual: dict[str, Any],
) -> MetricResult:
    """Check whether expected fields exist and match."""
    if not expected:
        return MetricResult(
            name="required_field_accuracy",
            score=1.0,
            threshold=1.0,
            passed=True,
        )

    matched = sum(
        1 for key, value in expected.items()
        if key in actual and actual[key] == value
    )
    score = matched / len(expected)

    return MetricResult(
        name="required_field_accuracy",
        score=score,
        threshold=1.0,
        passed=score == 1.0,
        details={
            "expected_fields": list(expected.keys()),
            "missing_or_incorrect": [
                key
                for key, value in expected.items()
                if key not in actual or actual[key] != value
            ],
        },
    )