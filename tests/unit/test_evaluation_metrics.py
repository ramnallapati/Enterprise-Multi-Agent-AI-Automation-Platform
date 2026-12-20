import pytest

from src.evaluation.metrics import (
    calculate_weighted_score,
    exact_match_score,
    keyword_coverage,
    latency_score,
    success_rate,
    token_precision_recall_f1,
)


def test_exact_match_normalizes_text():
    assert exact_match_score("Hello, World!", "hello world") == 1.0


def test_exact_match_returns_zero_for_different_text():
    assert exact_match_score("hello", "goodbye") == 0.0


def test_token_precision_recall_f1():
    precision, recall, f1 = token_precision_recall_f1(
        "the quick brown fox",
        "the quick fox",
    )

    assert precision == pytest.approx(1.0)
    assert recall == pytest.approx(0.75)
    assert f1 == pytest.approx(0.857142857)


def test_token_metric_handles_empty_text():
    assert token_precision_recall_f1("", "") == (1.0, 1.0, 1.0)


def test_keyword_coverage():
    score = keyword_coverage(
        "The platform uses Python and FastAPI.",
        ["Python", "FastAPI", "Redis"],
    )

    assert score == pytest.approx(2 / 3)


def test_keyword_coverage_with_no_keywords():
    assert keyword_coverage("some text", []) == 1.0


def test_weighted_score():
    score = calculate_weighted_score(
        {"accuracy": 0.8, "relevance": 0.6},
        {"accuracy": 3, "relevance": 1},
    )

    assert score == pytest.approx(0.75)


def test_weighted_score_without_weights():
    assert calculate_weighted_score(
        {"a": 0.8, "b": 0.6}
    ) == pytest.approx(0.7)


def test_latency_score():
    assert latency_score(500, 1000) == 1.0
    assert latency_score(2000, 1000) == 0.5


def test_latency_score_rejects_invalid_target():
    with pytest.raises(ValueError):
        latency_score(100, 0)


def test_success_rate():
    assert success_rate(8, 10) == 0.8


def test_success_rate_with_zero_total():
    assert success_rate(0, 0) == 0.0


def test_success_rate_rejects_invalid_counts():
    with pytest.raises(ValueError):
        success_rate(11, 10)