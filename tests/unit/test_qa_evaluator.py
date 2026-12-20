from uuid import uuid4

from src.qa.evaluator import QAEvaluator
from src.qa.models import QADecision, QAEvaluationRequest


def make_request(output):
    return QAEvaluationRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        agent_id="research_agent",
        task="Explain AI automation benefits for enterprise workflows.",
        output=output,
        minimum_score=75,
    )


def test_evaluator_accepts_good_output():
    evaluator = QAEvaluator()

    output = """
    AI automation improves enterprise workflows by reducing repetitive
    tasks and improving operational efficiency.

    Key benefits include:
    - Faster processing.
    - Reduced manual work.
    - Improved workflow consistency.
    - Better operational visibility.
    """

    result = evaluator.evaluate(make_request(output))

    assert result.decision == QADecision.PASS
    assert result.overall_score >= 75


def test_evaluator_requests_revision_for_empty_output():
    evaluator = QAEvaluator()

    result = evaluator.evaluate(make_request(""))

    assert result.decision == QADecision.REVISION_REQUIRED
    assert result.requires_human_review is True


def test_evaluator_returns_recommendations():
    evaluator = QAEvaluator()

    result = evaluator.evaluate(
        make_request("AI automation is useful.")
    )

    assert result.recommendations
    assert result.criteria_results
    assert result.summary