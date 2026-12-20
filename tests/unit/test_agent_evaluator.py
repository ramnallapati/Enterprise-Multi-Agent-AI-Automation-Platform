import pytest

from src.evaluation.agent_evaluator import AgentEvaluator
from src.evaluation.models import EvaluationCategory, EvaluationStatus


@pytest.fixture
def evaluator():
    return AgentEvaluator()


def test_agent_evaluation_passes(evaluator):
    result = evaluator.evaluate(
        agent_name="research_agent",
        expected_answer="Python is a programming language",
        actual_answer="Python is a programming language",
        expected_tools=["web_search"],
        actual_tools=["web_search"],
        required_keywords=["Python", "programming"],
    )

    assert result.category == EvaluationCategory.AGENT
    assert result.status == EvaluationStatus.PASSED
    assert result.score == 1.0


def test_agent_evaluation_detects_bad_answer(evaluator):
    result = evaluator.evaluate(
        agent_name="research_agent",
        expected_answer="Python is a programming language",
        actual_answer="I enjoy playing football",
    )

    assert result.status != EvaluationStatus.PASSED
    assert result.score < 1.0
    assert result.errors


def test_agent_evaluation_detects_wrong_tool(evaluator):
    result = evaluator.evaluate(
        agent_name="research_agent",
        expected_answer="Research completed",
        actual_answer="Research completed",
        expected_tools=["web_search"],
        actual_tools=["calculator"],
    )

    tool_metric = next(
        metric
        for metric in result.metrics
        if metric.name == "tool_selection_accuracy"
    )

    assert tool_metric.passed is False


def test_agent_evaluation_rejects_empty_agent_name(evaluator):
    with pytest.raises(ValueError):
        evaluator.evaluate(
            agent_name=" ",
            expected_answer="expected",
            actual_answer="actual",
        )


def test_agent_evaluation_preserves_metadata(evaluator):
    result = evaluator.evaluate(
        agent_name="research_agent",
        expected_answer="done",
        actual_answer="done",
        metadata={"test_case": "case_001"},
    )

    assert result.metadata["test_case"] == "case_001"