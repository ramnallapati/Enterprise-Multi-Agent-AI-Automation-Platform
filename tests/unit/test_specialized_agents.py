
from src.agents.metadata import AgentMetadata, AgentStatus, AgentType
from src.agents.specialized import (
    CodingAgent,
    DataAnalysisAgent,
    PlanningAgent,
    ResearchAgent,
)


def test_all_specialized_agents_are_registered_by_default():
    agents = [
        ResearchAgent(),
        PlanningAgent(),
        DataAnalysisAgent(),
        CodingAgent(),
    ]

    assert len(agents) == 4

    for agent in agents:
        assert agent.is_active is False
        assert agent.metadata.status == AgentStatus.REGISTERED


def test_specialized_agent_types():
    assert ResearchAgent().metadata.agent_type == AgentType.RESEARCH
    assert PlanningAgent().metadata.agent_type == AgentType.PLANNING
    assert (
        DataAnalysisAgent().metadata.agent_type
        == AgentType.DATA_ANALYSIS
    )
    assert CodingAgent().metadata.agent_type == AgentType.CODING


def test_agent_ids_remain_compatible_with_phase5():
    assert ResearchAgent().agent_id == "research_agent"
    assert PlanningAgent().agent_id == "planning_agent"
    assert DataAnalysisAgent().agent_id == "data_analysis_agent"
    assert CodingAgent().agent_id == "coding_agent"
