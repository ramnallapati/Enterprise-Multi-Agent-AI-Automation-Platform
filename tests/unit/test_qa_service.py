from uuid import uuid4

import pytest

from src.qa.exceptions import QAInputValidationError
from src.qa.models import QADecision
from src.qa.service import QAService


@pytest.mark.asyncio
async def test_service_evaluates_output():
    service = QAService()

    result = await service.evaluate_output(
        workflow_id=uuid4(),
        tenant_id=uuid4(),
        agent_id="research_agent",
        task="Explain enterprise AI automation benefits.",
        output=(
            "Enterprise AI automation improves workflows by reducing "
            "repetitive tasks and improving efficiency. "
            "It also supports better operational consistency."
        ),
    )

    assert result.decision in QADecision
    assert 0 <= result.overall_score <= 100


@pytest.mark.asyncio
async def test_service_rejects_empty_agent_id():
    service = QAService()

    with pytest.raises(QAInputValidationError):
        await service.evaluate_output(
            workflow_id=uuid4(),
            tenant_id=uuid4(),
            agent_id=" ",
            task="Explain AI automation.",
            output="AI automation improves workflows.",
        )


@pytest.mark.asyncio
async def test_service_rejects_invalid_score():
    service = QAService()

    with pytest.raises(QAInputValidationError):
        await service.evaluate_output(
            workflow_id=uuid4(),
            tenant_id=uuid4(),
            agent_id="research_agent",
            task="Explain AI automation.",
            output="AI automation improves workflows.",
            minimum_score=150,
        )