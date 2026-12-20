from src.evaluation.evaluators import (
    evaluate_answer,
    evaluate_required_fields,
    evaluate_tool_execution,
)


def test_evaluate_answer():
    metrics = evaluate_answer(
        expected_answer="Python is a programming language",
        actual_answer="Python is a programming language",
        required_keywords=["Python", "programming"],
    )

    assert len(metrics) == 3
    assert metrics[0].score == 1.0
    assert metrics[2].passed is True


def test_evaluate_answer_with_poor_similarity():
    metrics = evaluate_answer(
        expected_answer="Python is a programming language",
        actual_answer="I like cooking",
    )

    assert metrics[0].score < 0.7
    assert metrics[0].passed is False


def test_evaluate_tool_execution():
    metric = evaluate_tool_execution(
        expected_tools=["search", "calculator"],
        actual_tools=["search", "calculator"],
    )

    assert metric.passed is True
    assert metric.score == 1.0


def test_evaluate_tool_execution_detects_missing_tool():
    metric = evaluate_tool_execution(
        expected_tools=["search", "calculator"],
        actual_tools=["search"],
    )

    assert metric.passed is False
    assert metric.details["missing_tools"] == ["calculator"]


def test_evaluate_required_fields():
    metric = evaluate_required_fields(
        expected={"name": "Research", "status": "complete"},
        actual={"name": "Research", "status": "complete"},
    )

    assert metric.passed is True
    assert metric.score == 1.0


def test_evaluate_required_fields_detects_missing_value():
    metric = evaluate_required_fields(
        expected={"name": "Research", "status": "complete"},
        actual={"name": "Research"},
    )

    assert metric.passed is False
    assert metric.score == 0.5