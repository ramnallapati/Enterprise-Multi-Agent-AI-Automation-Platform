from uuid import uuid4

import pytest

from src.qa.agent import QAAgent
from src.qa.models import QADecision


@pytest.mark.asyncio
async def test_qa_agent_evaluates_agent_output():
    agent = QAAgent()

    result = await agent.evaluate(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        agent_id="planning_agent",
        task="Create an enterprise AI implementation plan.",
        output=(
            "The enterprise AI implementation plan includes "
            "requirements analysis, system design, development, "
            "testing, deployment, and monitoring. "
            "Each stage should have clear ownership and measurable "
            "acceptance criteria."
        ),
    )

    assert result.agent_id == "planning_agent"
    assert result.decision in QADecision


@pytest.mark.asyncio
async def test_qa_agent_requests_revision_for_weak_output():
    agent = QAAgent()

    result = await agent.evaluate(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        agent_id="coding_agent",
        task="Build a secure enterprise API.",
        output="Done.",
    )

    assert result.decision == QADecision.REVISION_REQUIRED
    assert result.requires_human_review is True