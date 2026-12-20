
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest

from src.agents.context import AgentContext
from src.agents.metadata import AgentType
from src.agents.specialized import (
    CodingAgent,
    DataAnalysisAgent,
    PlanningAgent,
    ResearchAgent,
)


@pytest.fixture
def agent_context():
    return AgentContext(
        tenant_id=uuid4(),
        user_id=uuid4(),
        metadata={
            "workflow_id": "workflow-test",
            "step_id": "step_1",
        },
    )


@pytest.fixture
def fake_llm_result():
    return {
        "content": "Generated test response.",
        "provider": "groq",
        "model": "test-model",
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 20,
            "total_tokens": 30,
        },
        "tool_calls": 0,
    }


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("agent_class", "agent_type"),
    [
        (ResearchAgent, AgentType.RESEARCH),
        (PlanningAgent, AgentType.PLANNING),
        (DataAnalysisAgent, AgentType.DATA_ANALYSIS),
        (CodingAgent, AgentType.CODING),
    ],
)
async def test_specialized_agent_uses_llm(
    agent_class,
    agent_type,
    agent_context,
    fake_llm_result,
):
    agent = agent_class()

    fake_service = SimpleNamespace(
        generate_for_agent=AsyncMock(
            return_value=fake_llm_result
        )
    )

    with (
        patch(
            "src.agents.specialized.research_agent.get_llm_service",
            return_value=fake_service,
        ),
        patch(
            "src.agents.specialized.planning_agent.get_llm_service",
            return_value=fake_service,
        ),
        patch(
            "src.agents.specialized.data_analysis_agent.get_llm_service",
            return_value=fake_service,
        ),
        patch(
            "src.agents.specialized.coding_agent.get_llm_service",
            return_value=fake_service,
        ),
    ):
        result = await agent.process(
            task="Complete the assigned task",
            context=agent_context,
        )

    assert result["execution_mode"] == "llm_with_tools"
    assert result["answer"] == "Generated test response."
    assert result["model"] == "test-model"
    assert result["provider"] == "groq"

    fake_service.generate_for_agent.assert_awaited_once()

    assert (
        fake_service.generate_for_agent.await_args.kwargs[
            "agent_type"
        ]
        == agent_type
    )
