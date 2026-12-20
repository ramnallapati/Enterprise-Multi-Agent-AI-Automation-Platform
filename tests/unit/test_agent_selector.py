
from types import SimpleNamespace

import pytest

from src.agents.metadata import AgentType
from src.orchestration.exceptions import AgentSelectionError
from src.orchestration.selector import AgentSelector


class FakeRegistry:
    def __init__(self, agents):
        self.agents = agents

    def list_agents(self):
        return self.agents


def make_agent(agent_id, agent_type, is_active=True):
    return SimpleNamespace(
        agent_id=agent_id,
        is_active=is_active,
        metadata=SimpleNamespace(agent_type=agent_type),
    )


def test_select_research_agent():
    research = make_agent(
        "research_agent",
        AgentType.RESEARCH,
    )

    selector = AgentSelector()

    selected = selector.select(
        "Research the AI market",
        FakeRegistry([research]),
    )

    assert selected.agent_id == "research_agent"


def test_select_data_analysis_agent():
    data_agent = make_agent(
        "data_analysis_agent",
        AgentType.DATA_ANALYSIS,
    )

    selector = AgentSelector()

    selected = selector.select(
        "Analyze this customer dataset",
        FakeRegistry([data_agent]),
    )

    assert selected.agent_id == "data_analysis_agent"


def test_explicit_agent_selection():
    research = make_agent(
        "research_agent",
        AgentType.RESEARCH,
    )
    coding = make_agent(
        "coding_agent",
        AgentType.CODING,
    )

    selector = AgentSelector()

    selected = selector.select(
        task="Write Python code",
        registry=FakeRegistry([research, coding]),
        agent_id="coding_agent",
    )

    assert selected.agent_id == "coding_agent"


def test_inactive_agent_is_not_selected():
    inactive = make_agent(
        "research_agent",
        AgentType.RESEARCH,
        is_active=False,
    )

    selector = AgentSelector()

    with pytest.raises(AgentSelectionError):
        selector.select(
            "Research the AI market",
            FakeRegistry([inactive]),
        )


def test_missing_agent_raises_error():
    selector = AgentSelector()

    with pytest.raises(AgentSelectionError):
        selector.select(
            "Research the AI market",
            FakeRegistry([]),
        )
