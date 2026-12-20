"""Tests for the base agent interface."""

from uuid import uuid4

import pytest

from src.agents.base import BaseAgent
from src.agents.context import AgentContext
from src.agents.exceptions import AgentInactiveError
from src.agents.metadata import AgentMetadata, AgentType
from src.agents.result import AgentExecutionStatus


class DummyAgent(BaseAgent):
    """Test implementation of BaseAgent."""

    def __init__(self):
        super().__init__(
            AgentMetadata(
                agent_id="dummy_agent",
                name="Dummy Agent",
                description="Agent used for testing.",
                agent_type=AgentType.RESEARCH,
            )
        )

    async def process(self, task, context):
        return {
            "task": task,
            "user_id": str(context.user_id),
        }


@pytest.fixture
def context():
    return AgentContext(
        tenant_id=uuid4(),
        user_id=uuid4(),
    )


@pytest.mark.asyncio
async def test_agent_execution(context):
    agent = DummyAgent()
    agent.activate()

    result = await agent.execute(
        task="Test task",
        context=context,
    )

    assert result.status == AgentExecutionStatus.SUCCESS
    assert result.agent_id == "dummy_agent"
    assert result.output["task"] == "Test task"


@pytest.mark.asyncio
async def test_inactive_agent_execution_fails(context):
    agent = DummyAgent()

    with pytest.raises(AgentInactiveError):
        await agent.execute(
            task="Test task",
            context=context,
        )


@pytest.mark.asyncio
async def test_empty_task_is_rejected(context):
    agent = DummyAgent()
    agent.activate()

    with pytest.raises(ValueError):
        await agent.execute(
            task="   ",
            context=context,
        )


@pytest.mark.asyncio
async def test_agent_receives_execution_context(context):
    agent = DummyAgent()
    agent.activate()

    result = await agent.execute(
        task="Context test",
        context=context,
    )

    assert result.execution_id == context.execution_id
    assert result.output["user_id"] == str(context.user_id)


def test_agent_lifecycle():
    agent = DummyAgent()

    assert agent.is_active is False

    agent.activate()

    assert agent.is_active is True

    agent.deactivate()

    assert agent.is_active is False