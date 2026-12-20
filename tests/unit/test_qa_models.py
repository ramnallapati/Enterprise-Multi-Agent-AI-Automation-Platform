from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.qa.models import (
    QADecision,
    QAEvaluationRequest,
    QAEvaluationResult,
)


def test_create_qa_request():
    request = QAEvaluationRequest(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        agent_id="research_agent",
        task="Research AI automation.",
        output="AI automation improves workflow efficiency.",
    )

    assert request.minimum_score == 75.0


def test_empty_task_is_rejected():
    with pytest.raises(ValidationError):
        QAEvaluationRequest(
            workflow_id=uuid4(),
            tenant_id=uuid4(),
            agent_id="research_agent",
            task="",
            output="Some output.",
        )


def test_minimum_score_bounds():
    with pytest.raises(ValidationError):
        QAEvaluationRequest(
            workflow_id=uuid4(),
            tenant_id=uuid4(),
            agent_id="research_agent",
            task="Research AI automation.",
            output="Some output.",
            minimum_score=110,
        )


def test_create_qa_result():
    result = QAEvaluationResult(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        agent_id="research_agent",
        decision=QADecision.PASS,
        overall_score=90,
        minimum_score=75,
        criteria_results=[],
        summary="Passed.",
    )

    assert result.decision == QADecision.PASS