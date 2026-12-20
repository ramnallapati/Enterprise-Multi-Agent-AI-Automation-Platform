
from src.agents.metadata import AgentType
from src.llm.prompts import (
    AGENT_SYSTEM_PROMPTS,
    build_prompts,
)


def test_all_agent_types_have_prompts():
    for agent_type in AgentType:
        assert agent_type in AGENT_SYSTEM_PROMPTS


def test_research_prompt():
    system, user = build_prompts(
        agent_type=AgentType.RESEARCH,
        task="Research enterprise AI",
    )

    assert "research agent" in system.lower()
    assert "Research enterprise AI" in user


def test_planning_prompt():
    system, user = build_prompts(
        agent_type=AgentType.PLANNING,
        task="Create a project roadmap",
    )

    assert "planning agent" in system.lower()
    assert "project roadmap" in user


def test_data_analysis_prompt():
    system, user = build_prompts(
        agent_type=AgentType.DATA_ANALYSIS,
        task="Analyze sales data",
    )

    assert "data analysis agent" in system.lower()
    assert "sales data" in user


def test_coding_prompt():
    system, user = build_prompts(
        agent_type=AgentType.CODING,
        task="Write Python code",
    )

    assert "software engineering agent" in system.lower()
    assert "Python code" in user


def test_context_is_included():
    _, user = build_prompts(
        agent_type=AgentType.RESEARCH,
        task="Research AI",
        context_metadata={
            "workflow_id": "workflow-123",
            "step_id": "step_1",
        },
    )

    assert "workflow-123" in user
    assert "step_1" in user
