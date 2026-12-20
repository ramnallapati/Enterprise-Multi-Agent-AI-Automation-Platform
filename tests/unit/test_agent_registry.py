"""Tests for the agent registry."""

import pytest

from src.agents.exceptions import (
    AgentAlreadyRegisteredError,
    AgentNotFoundError,
)
from src.agents.metadata import AgentStatus
from src.agents.registry import AgentRegistry
from src.agents.specialized import ResearchAgent, PlanningAgent


@pytest.fixture
def registry():
    return AgentRegistry()


def test_register_agent(registry):
    agent = ResearchAgent()

    registry.register(agent)

    assert registry.exists("research_agent")
    assert registry.count() == 1


def test_duplicate_registration_fails(registry):
    registry.register(ResearchAgent())

    with pytest.raises(AgentAlreadyRegisteredError):
        registry.register(ResearchAgent())


def test_get_registered_agent(registry):
    agent = ResearchAgent()
    registry.register(agent)

    retrieved = registry.get("research_agent")

    assert retrieved is agent


def test_get_unknown_agent_fails(registry):
    with pytest.raises(AgentNotFoundError):
        registry.get("unknown_agent")


def test_unregister_agent(registry):
    registry.register(ResearchAgent())

    removed = registry.unregister("research_agent")

    assert removed.agent_id == "research_agent"
    assert not registry.exists("research_agent")


def test_unregister_unknown_agent_fails(registry):
    with pytest.raises(AgentNotFoundError):
        registry.unregister("unknown_agent")


def test_list_agents(registry):
    registry.register(ResearchAgent())
    registry.register(PlanningAgent())

    agents = registry.list_agents()

    assert len(agents) == 2
    assert [agent.agent_id for agent in agents] == [
        "planning_agent",
        "research_agent",
    ]


def test_filter_agents_by_status(registry):
    registry.register(ResearchAgent())
    registry.register(PlanningAgent())

    registry.activate("research_agent")

    active_agents = registry.list_agents(
        status=AgentStatus.ACTIVE
    )

    assert len(active_agents) == 1
    assert active_agents[0].agent_id == "research_agent"


def test_registered_agent_starts_in_registered_state(registry):
    agent = ResearchAgent()

    registry.register(agent)

    assert agent.metadata.status == AgentStatus.REGISTERED